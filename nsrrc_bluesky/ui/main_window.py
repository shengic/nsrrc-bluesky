"""Main window wiring devices, RunEngine worker and the widgets together."""
from __future__ import annotations

import logging

from PySide6.QtCore import Qt, Slot
from PySide6.QtGui import QAction, QKeySequence
from PySide6.QtWidgets import (
    QDockWidget, QMainWindow, QMessageBox, QPlainTextEdit, QPushButton, QTabWidget,
)

from ..config import AppConfig
from ..data.writer import RunWriter
from ..engine import EngineWorker, start_engine_thread
from .device_panel import DevicePanel
from .plot_widget import LivePlot
from .run_browser import RunBrowser
from .scan_panel import ScanPanel
from .table_widget import LiveTable

log = logging.getLogger(__name__)


class MainWindow(QMainWindow):
    def __init__(self, cfg: AppConfig, devices: dict, errors: dict[str, str]):
        super().__init__()
        self.cfg = cfg
        self.devices = devices
        self.setWindowTitle(f"NSRRC Bluesky — {cfg.beamline}")
        self.resize(1400, 850)

        # ---- central: live plot / live table / run browser ----------------------
        self.tabs = QTabWidget()
        self.live_plot = LivePlot()
        self.live_table = LiveTable()
        self.browser = RunBrowser(cfg.data_dir)
        self.tabs.addTab(self.live_plot, "Live plot")
        self.tabs.addTab(self.live_table, "Live table")
        self.tabs.addTab(self.browser, "Saved runs")
        self.setCentralWidget(self.tabs)

        # ---- docks ------------------------------------------------------------------
        self.device_panel = DevicePanel(cfg, devices, errors)
        self.device_panel.setMinimumWidth(600)
        dev_dock = QDockWidget("Devices", self)
        dev_dock.setWidget(self.device_panel)
        self.addDockWidget(Qt.LeftDockWidgetArea, dev_dock)

        self.scan_panel = ScanPanel(cfg, devices)
        scan_dock = QDockWidget("Scan", self)
        scan_dock.setWidget(self.scan_panel)
        self.addDockWidget(Qt.RightDockWidgetArea, scan_dock)
        self.resizeDocks([dev_dock, scan_dock], [520, 400], Qt.Horizontal)

        self.log_view = QPlainTextEdit()
        self.log_view.setReadOnly(True)
        self.log_view.setMaximumBlockCount(2000)
        dock = QDockWidget("Log", self)
        dock.setWidget(self.log_view)
        self.addDockWidget(Qt.BottomDockWidgetArea, dock)

        # ---- RunEngine worker ------------------------------------------------------
        self.writer = RunWriter(cfg.data_dir)
        self.worker = EngineWorker(cfg.data_dir, cfg.beamline, extra_callbacks=[self.writer])
        self.worker.document.connect(self._on_document)
        self.worker.state_changed.connect(self._on_state)
        self.worker.plan_finished.connect(self._on_finished)
        self.worker.message.connect(self.log_line)
        self.thread = start_engine_thread(self.worker)

        self.scan_panel.plan_requested.connect(self.worker.submit)
        self.scan_panel.pause_requested.connect(self.worker.request_pause)
        self.scan_panel.resume_requested.connect(self.worker.resume)
        self.scan_panel.stop_requested.connect(self.worker.stop)
        self.scan_panel.abort_requested.connect(self.worker.abort)

        # ---- menu -------------------------------------------------------------------
        file_menu = self.menuBar().addMenu("&File")
        act = QAction("Show data folder path", self)
        act.triggered.connect(lambda: QMessageBox.information(self, "Data folder", str(cfg.data_dir)))
        file_menu.addAction(act)
        act = QAction("&Quit", self)
        act.setShortcut(QKeySequence.Quit)
        act.triggered.connect(self.close)
        file_menu.addAction(act)

        # ---- status bar: Exit button (goes through closeEvent's confirmation) ------
        self.exit_button = QPushButton("Exit")
        self.exit_button.setToolTip("Close the application (Ctrl+Q)")
        self.exit_button.clicked.connect(self.close)
        self.statusBar().addPermanentWidget(self.exit_button)

        self.statusBar().showMessage(f"config: {cfg.source}   data: {cfg.data_dir}")
        if errors:
            self.log_line(f"{len(errors)} device(s) failed to connect: {', '.join(errors)}")

    # ---- slots ------------------------------------------------------------------
    @Slot(str, dict)
    def _on_document(self, name, doc):
        self.live_plot(name, doc)
        self.live_table(name, doc)
        if name == "start":
            self.log_line(f"run started: scan_id={doc.get('scan_id')} uid={doc['uid'][:8]} plan={doc.get('plan_name')}")
            self.tabs.setCurrentWidget(self.live_plot)
        elif name == "stop":
            self.log_line(f"run finished: exit_status={doc.get('exit_status')} events={doc.get('num_events')}")

    @Slot(str)
    def _on_state(self, state):
        self.scan_panel.set_state(state)
        self.statusBar().showMessage(f"RunEngine: {state}")

    @Slot(list, str)
    def _on_finished(self, uids, error):
        if error:
            self.log_line(f"ERROR: {error}")
        elif uids:
            self.log_line(f"saved: {self.writer.last_run_dir}")
        self.browser.refresh()

    @Slot(str)
    def log_line(self, text):
        self.log_view.appendPlainText(text)
        log.info(text)

    def closeEvent(self, event):
        if self.worker.state != "idle":
            if QMessageBox.question(self, "Quit", "A plan is running. Quit anyway?") != QMessageBox.Yes:
                event.ignore()
                return
            self.worker.request_pause()
        self.worker.shutdown()
        self.thread.join(3.0)
        event.accept()
