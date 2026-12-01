"""Scan setup form + RunEngine control buttons."""
from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QDoubleSpinBox, QFormLayout, QGridLayout, QGroupBox,
    QHBoxLayout, QLabel, QLineEdit, QPushButton, QSpinBox, QStackedWidget, QVBoxLayout,
    QWidget,
)

from .. import plans
from ..config import AppConfig


def _dspin(val=0.0, dec=4):
    s = QDoubleSpinBox()
    s.setDecimals(dec)
    s.setRange(-1e9, 1e9)
    s.setValue(val)
    return s


def _ispin(val=1, lo=1, hi=1_000_000):
    s = QSpinBox()
    s.setRange(lo, hi)
    s.setValue(val)
    return s


class ScanPanel(QWidget):
    plan_requested = Signal(object, str)   # (plan generator, description)
    pause_requested = Signal()
    resume_requested = Signal()
    stop_requested = Signal()
    abort_requested = Signal()

    def __init__(self, cfg: AppConfig, devices: dict, parent=None):
        super().__init__(parent)
        self.cfg = cfg
        self.devices = devices
        root = QVBoxLayout(self)

        # ---- detectors --------------------------------------------------------
        det_box = QGroupBox("Detectors to record")
        det_lay = QGridLayout(det_box)
        self.det_checks: dict[str, QCheckBox] = {}
        for i, dc in enumerate(cfg.detectors):
            cb = QCheckBox(dc.label)
            cb.setChecked(True)
            cb.setToolTip(dc.pv)
            self.det_checks[dc.name] = cb
            det_lay.addWidget(cb, i // 2, i % 2)
        root.addWidget(det_box)

        # ---- plan type ----------------------------------------------------------
        plan_box = QGroupBox("Plan")
        plan_lay = QVBoxLayout(plan_box)
        self.plan_type = QComboBox()
        self.plan_type.addItems(["Count (time series)", "1D scan", "1D relative scan", "2D grid scan"])
        plan_lay.addWidget(self.plan_type)
        self.stack = QStackedWidget()
        plan_lay.addWidget(self.stack)
        root.addWidget(plan_box)

        pos_names = [dc.name for dc in cfg.positioners]
        pos_labels = [f"{dc.label} ({dc.name})" for dc in cfg.positioners]

        # count page
        page = QWidget(); f = QFormLayout(page)
        self.count_num = _ispin(10); self.count_delay = _dspin(0.5, 3)
        f.addRow("Points", self.count_num); f.addRow("Delay (s)", self.count_delay)
        self.stack.addWidget(page)

        # 1D page (shared by abs / rel)
        page = QWidget(); f = QFormLayout(page)
        self.scan_motor = QComboBox(); self.scan_motor.addItems(pos_labels)
        self.scan_start = _dspin(-1.0); self.scan_stop = _dspin(1.0); self.scan_num = _ispin(11)
        f.addRow("Motor", self.scan_motor); f.addRow("Start", self.scan_start)
        f.addRow("Stop", self.scan_stop); f.addRow("Points", self.scan_num)
        self.stack.addWidget(page)
        self.stack.addWidget(QLabel("(uses the 1D scan settings above, relative to current position)"))

        # 2D page
        page = QWidget(); f = QFormLayout(page)
        self.g_slow = QComboBox(); self.g_slow.addItems(pos_labels)
        self.g_fast = QComboBox(); self.g_fast.addItems(pos_labels)
        if len(pos_labels) > 1:
            self.g_fast.setCurrentIndex(1)
        self.g_s0, self.g_s1, self.g_sn = _dspin(-1), _dspin(1), _ispin(5)
        self.g_f0, self.g_f1, self.g_fn = _dspin(-1), _dspin(1), _ispin(5)
        self.g_snake = QCheckBox("Snake fast axis"); self.g_snake.setChecked(True)
        self.g_rel = QCheckBox("Relative to current positions")
        f.addRow("Slow motor", self.g_slow)
        row = QHBoxLayout(); row.addWidget(self.g_s0); row.addWidget(self.g_s1); row.addWidget(self.g_sn)
        f.addRow("start / stop / points", row)
        f.addRow("Fast motor", self.g_fast)
        row = QHBoxLayout(); row.addWidget(self.g_f0); row.addWidget(self.g_f1); row.addWidget(self.g_fn)
        f.addRow("start / stop / points", row)
        f.addRow(self.g_snake); f.addRow(self.g_rel)
        self.stack.addWidget(page)

        self.plan_type.currentIndexChanged.connect(self._on_plan_type)
        self._pos_names = pos_names

        # ---- metadata -----------------------------------------------------------
        md_box = QGroupBox("Metadata (saved with the run)")
        md_lay = QFormLayout(md_box)
        self.md_sample = QLineEdit(); self.md_comment = QLineEdit(); self.md_user = QLineEdit()
        md_lay.addRow("Sample", self.md_sample); md_lay.addRow("User", self.md_user)
        md_lay.addRow("Comment", self.md_comment)
        root.addWidget(md_box)

        # ---- controls -----------------------------------------------------------
        ctl = QGroupBox("RunEngine")
        ctl_lay = QGridLayout(ctl)
        self.run_btn = QPushButton("▶ Run"); self.run_btn.setStyleSheet("background:#27ae60;color:white;font-weight:bold;")
        self.pause_btn = QPushButton("⏸ Pause"); self.resume_btn = QPushButton("⏵ Resume")
        self.stop_btn = QPushButton("■ Stop (keep data)"); self.abort_btn = QPushButton("✖ Abort")
        self.abort_btn.setStyleSheet("background:#c0392b;color:white;")
        ctl_lay.addWidget(self.run_btn, 0, 0, 1, 2)
        ctl_lay.addWidget(self.pause_btn, 1, 0); ctl_lay.addWidget(self.resume_btn, 1, 1)
        ctl_lay.addWidget(self.stop_btn, 2, 0); ctl_lay.addWidget(self.abort_btn, 2, 1)
        self.state_label = QLabel("state: idle")
        ctl_lay.addWidget(self.state_label, 3, 0, 1, 2)
        root.addWidget(ctl)
        root.addStretch(1)

        self.run_btn.clicked.connect(self._run)
        self.pause_btn.clicked.connect(self.pause_requested)
        self.resume_btn.clicked.connect(self.resume_requested)
        self.stop_btn.clicked.connect(self.stop_requested)
        self.abort_btn.clicked.connect(self.abort_requested)
        self.set_state("idle")

    # ------------------------------------------------------------------------
    def _on_plan_type(self, idx):
        self.stack.setCurrentIndex(1 if idx == 2 else idx)

    def set_state(self, state: str):
        self.state_label.setText(f"state: {state}")
        idle, running, paused = state == "idle", state == "running", state == "paused"
        self.run_btn.setEnabled(idle)
        self.pause_btn.setEnabled(running)
        self.resume_btn.setEnabled(paused)
        self.stop_btn.setEnabled(paused)
        self.abort_btn.setEnabled(paused)
        colour = {"idle": "#7f8c8d", "running": "#27ae60", "paused": "#f39c12"}.get(state, "#c0392b")
        self.state_label.setStyleSheet(f"color:{colour};font-weight:bold;")

    def selected_detectors(self):
        return [self.devices[n] for n, cb in self.det_checks.items() if cb.isChecked()]

    def metadata(self) -> dict:
        md = {"beamline": self.cfg.beamline}
        for key, w in (("sample", self.md_sample), ("user", self.md_user), ("comment", self.md_comment)):
            if w.text().strip():
                md[key] = w.text().strip()
        return md

    def _motor(self, combo: QComboBox):
        return self.devices[self._pos_names[combo.currentIndex()]]

    def _run(self):
        dets = self.selected_detectors()
        if not dets:
            self.state_label.setText("select at least one detector")
            return
        md = self.metadata()
        kind = self.plan_type.currentIndex()
        if kind == 0:
            plan = plans.count_plan(dets, self.count_num.value(), self.count_delay.value(), md=md)
            desc = f"count x{self.count_num.value()}"
        elif kind in (1, 2):
            m = self._motor(self.scan_motor)
            plan = plans.scan_1d(dets, m, self.scan_start.value(), self.scan_stop.value(),
                                 self.scan_num.value(), relative=(kind == 2), md=md)
            desc = f"{'rel_' if kind == 2 else ''}scan {m.name} {self.scan_start.value()}..{self.scan_stop.value()} n={self.scan_num.value()}"
        else:
            slow, fast = self._motor(self.g_slow), self._motor(self.g_fast)
            if slow is fast:
                self.state_label.setText("slow and fast motors must differ")
                return
            plan = plans.grid_2d(dets, slow, self.g_s0.value(), self.g_s1.value(), self.g_sn.value(),
                                 fast, self.g_f0.value(), self.g_f1.value(), self.g_fn.value(),
                                 snake=self.g_snake.isChecked(), relative=self.g_rel.isChecked(), md=md)
            desc = f"grid {slow.name} x {fast.name} ({self.g_sn.value()}x{self.g_fn.value()})"
        self.plan_requested.emit(plan, desc)
