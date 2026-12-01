"""Live plot driven by Bluesky documents (pyqtgraph)."""
from __future__ import annotations

import pyqtgraph as pg
from PySide6.QtWidgets import QComboBox, QHBoxLayout, QLabel, QVBoxLayout, QWidget

PENS = ["#1f77b4", "#ff7f0e", "#2ca02c", "#d62728", "#9467bd", "#8c564b", "#e377c2", "#17becf"]


class LivePlot(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        pg.setConfigOptions(antialias=True, background="w", foreground="k")
        lay = QVBoxLayout(self)
        top = QHBoxLayout()
        top.addWidget(QLabel("x axis:"))
        self.x_combo = QComboBox()
        self.x_combo.currentTextChanged.connect(self._redraw)
        top.addWidget(self.x_combo)
        top.addStretch(1)
        self.title = QLabel("")
        top.addWidget(self.title)
        lay.addLayout(top)
        self.plot = pg.PlotWidget()
        self.plot.addLegend(offset=(10, 10))
        self.plot.showGrid(x=True, y=True, alpha=0.3)
        lay.addWidget(self.plot)
        self._reset()

    def _reset(self):
        self._x_key = None
        self._y_keys: list[str] = []
        self._data: dict[str, list] = {}
        self._curves: dict[str, pg.PlotDataItem] = {}
        self._descriptor_uid = None
        self.plot.clear()
        self.plot.addLegend(offset=(10, 10))

    # ---- Bluesky document entry point ---------------------------------------
    def __call__(self, name: str, doc: dict):
        getattr(self, f"_{name}", lambda d: None)(doc)

    def _start(self, doc):
        self._reset()
        self.title.setText(f"scan {doc.get('scan_id')}  {doc.get('plan_name', '')}")
        self._motors = list(doc.get("motors") or [])
        self._detectors = list(doc.get("detectors") or [])

    def _descriptor(self, doc):
        if doc.get("name") != "primary":
            return
        self._descriptor_uid = doc["uid"]
        keys = list(doc["data_keys"])
        x_candidates = ["seq_num"] + [k for k in keys if k in self._motors] + [k for k in keys if k not in self._motors]
        self.x_combo.blockSignals(True)
        self.x_combo.clear()
        self.x_combo.addItems(x_candidates)
        default = self._motors[0] if self._motors and self._motors[0] in keys else "seq_num"
        self.x_combo.setCurrentText(default)
        self.x_combo.blockSignals(False)
        self._x_key = default
        self._y_keys = [k for k in keys if k in self._detectors] or [k for k in keys if k not in self._motors]
        self._data = {k: [] for k in keys}
        self._data["seq_num"] = []
        for i, k in enumerate(self._y_keys):
            self._curves[k] = self.plot.plot([], [], pen=pg.mkPen(PENS[i % len(PENS)], width=2),
                                             symbol="o", symbolSize=6, symbolBrush=PENS[i % len(PENS)], name=k)
        self.plot.setLabel("bottom", self._x_key)

    def _event(self, doc):
        if doc["descriptor"] != self._descriptor_uid:
            return
        self._data["seq_num"].append(doc["seq_num"])
        for k in self._data:
            if k == "seq_num":
                continue
            v = doc["data"].get(k)
            try:
                self._data[k].append(float(v))
            except (TypeError, ValueError):
                self._data[k].append(float("nan"))
        self._redraw()

    def _redraw(self, *_):
        x_key = self.x_combo.currentText() or self._x_key
        if not x_key or x_key not in self._data:
            return
        self._x_key = x_key
        self.plot.setLabel("bottom", x_key)
        x = self._data[x_key]
        for k, curve in self._curves.items():
            y = self._data.get(k, [])
            n = min(len(x), len(y))
            curve.setData(x[:n], y[:n])
