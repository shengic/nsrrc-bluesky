"""Browse runs saved on disk and plot their primary table."""
from __future__ import annotations

import datetime as _dt
import json
from pathlib import Path

import pandas as pd
import pyqtgraph as pg
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox, QHBoxLayout, QLabel, QPushButton, QSplitter, QTableWidget,
    QTableWidgetItem, QTextEdit, QVBoxLayout, QWidget,
)

from ..data.writer import list_runs


class RunBrowser(QWidget):
    def __init__(self, data_dir: Path, parent=None):
        super().__init__(parent)
        self.data_dir = Path(data_dir)
        lay = QVBoxLayout(self)
        top = QHBoxLayout()
        self.refresh_btn = QPushButton("Refresh")
        self.refresh_btn.clicked.connect(self.refresh)
        top.addWidget(self.refresh_btn)
        self.path_label = QLabel(str(self.data_dir))
        top.addWidget(self.path_label)
        top.addStretch(1)
        lay.addLayout(top)

        split = QSplitter(Qt.Horizontal)
        self.table = QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels(["scan", "time", "plan", "sample", "folder"])
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.itemSelectionChanged.connect(self._load_selected)
        split.addWidget(self.table)

        right = QWidget(); rl = QVBoxLayout(right)
        axes = QHBoxLayout()
        axes.addWidget(QLabel("x:")); self.x_combo = QComboBox(); axes.addWidget(self.x_combo)
        axes.addWidget(QLabel("y:")); self.y_combo = QComboBox(); axes.addWidget(self.y_combo)
        axes.addStretch(1)
        rl.addLayout(axes)
        self.plot = pg.PlotWidget(background="w"); self.plot.showGrid(x=True, y=True, alpha=0.3)
        rl.addWidget(self.plot, 3)
        self.meta = QTextEdit(); self.meta.setReadOnly(True)
        rl.addWidget(self.meta, 1)
        split.addWidget(right)
        split.setSizes([400, 700])
        lay.addWidget(split)
        self.x_combo.currentTextChanged.connect(self._replot)
        self.y_combo.currentTextChanged.connect(self._replot)
        self._df = None
        self.refresh()

    def refresh(self):
        self._runs = list_runs(self.data_dir)
        self.table.setRowCount(0)
        for doc in self._runs:
            r = self.table.rowCount(); self.table.insertRow(r)
            ts = _dt.datetime.fromtimestamp(doc.get("time", 0)).strftime("%Y-%m-%d %H:%M:%S")
            for c, txt in enumerate([str(doc.get("scan_id", "")), ts, str(doc.get("plan_name", "")),
                                     str(doc.get("sample", "")), Path(doc["_path"]).name]):
                self.table.setItem(r, c, QTableWidgetItem(txt))
        self.table.resizeColumnsToContents()

    def _load_selected(self):
        rows = {i.row() for i in self.table.selectedItems()}
        if not rows:
            return
        doc = self._runs[min(rows)]
        run_dir = Path(doc["_path"])
        shown = {k: v for k, v in doc.items() if not k.startswith("_")}
        self.meta.setPlainText(json.dumps(shown, indent=2, default=str))
        csv = run_dir / "primary.csv"
        self._df = pd.read_csv(csv) if csv.exists() else None
        for combo in (self.x_combo, self.y_combo):
            combo.blockSignals(True); combo.clear()
        if self._df is not None:
            cols = [c for c in self._df.columns if c != "time"]
            self.x_combo.addItems(cols); self.y_combo.addItems(cols)
            motors = doc.get("motors") or []
            dets = doc.get("detectors") or []
            self.x_combo.setCurrentText(motors[0] if motors and motors[0] in cols else "seq_num")
            if dets and dets[0] in cols:
                self.y_combo.setCurrentText(dets[0])
            elif len(cols) > 1:
                self.y_combo.setCurrentIndex(1)
        for combo in (self.x_combo, self.y_combo):
            combo.blockSignals(False)
        self._replot()

    def _replot(self, *_):
        self.plot.clear()
        if self._df is None:
            return
        x, y = self.x_combo.currentText(), self.y_combo.currentText()
        if x in self._df and y in self._df:
            self.plot.plot(self._df[x].to_numpy(dtype=float), self._df[y].to_numpy(dtype=float),
                           pen=pg.mkPen("#1f77b4", width=2), symbol="o", symbolSize=6)
            self.plot.setLabel("bottom", x); self.plot.setLabel("left", y)
