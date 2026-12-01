"""Live table of the primary stream."""
from __future__ import annotations

import datetime as _dt

from PySide6.QtWidgets import QTableWidget, QTableWidgetItem


class LiveTable(QTableWidget):
    def __init__(self, parent=None):
        super().__init__(0, 0, parent)
        self._descriptor_uid = None
        self._keys: list[str] = []

    def __call__(self, name, doc):
        if name == "start":
            self.clear(); self.setRowCount(0); self.setColumnCount(0); self._descriptor_uid = None
        elif name == "descriptor" and doc.get("name") == "primary":
            self._descriptor_uid = doc["uid"]
            self._keys = list(doc["data_keys"])
            self.setColumnCount(len(self._keys) + 2)
            self.setHorizontalHeaderLabels(["#", "time"] + self._keys)
        elif name == "event" and doc["descriptor"] == self._descriptor_uid:
            r = self.rowCount()
            self.insertRow(r)
            self.setItem(r, 0, QTableWidgetItem(str(doc["seq_num"])))
            self.setItem(r, 1, QTableWidgetItem(_dt.datetime.fromtimestamp(doc["time"]).strftime("%H:%M:%S.%f")[:-3]))
            for c, k in enumerate(self._keys, start=2):
                v = doc["data"].get(k)
                txt = f"{v:.5g}" if isinstance(v, (int, float)) else str(v)
                self.setItem(r, c, QTableWidgetItem(txt))
            self.scrollToBottom()
