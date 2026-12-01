"""Live device panel: positioners (readback / setpoint / move / stop / tweak) and monitors."""
from __future__ import annotations

import logging

from PySide6.QtCore import QObject, Qt, Signal
from PySide6.QtWidgets import (
    QDoubleSpinBox, QFormLayout, QGridLayout, QGroupBox, QLabel, QPushButton,
    QScrollArea, QVBoxLayout, QWidget,
)

from ..config import AppConfig, DeviceConfig
from ..devices import positioner_info

log = logging.getLogger(__name__)


class _Relay(QObject):
    """ophyd callbacks arrive on the CA thread; this hops them to the GUI thread."""
    value = Signal(object)


class PositionerRow(QWidget):
    def __init__(self, dev, dc: DeviceConfig, connected: bool, parent=None):
        super().__init__(parent)
        self.dev = dev
        self.dc = dc
        self.info = positioner_info(dev, dc)
        self._relay = _Relay()
        self._relay.value.connect(self._on_readback)

        lay = QGridLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        name = QLabel(f"<b>{dc.label}</b>")
        name.setToolTip(dc.pv)
        self.readback = QLabel("---")
        self.readback.setMinimumWidth(90)
        self.readback.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        self.readback.setStyleSheet("font-family: monospace; font-size: 14px;")
        units = QLabel(self.info.units)

        self.setpoint = QDoubleSpinBox()
        self.setpoint.setDecimals(4)
        self.setpoint.setRange(-1e9, 1e9)
        self.setpoint.setSingleStep(dc.step)
        self.move_btn = QPushButton("Move")
        self.stop_btn = QPushButton("Stop")
        self.stop_btn.setStyleSheet("background:#c0392b;color:white;")
        self.tweak = QDoubleSpinBox()
        self.tweak.setDecimals(4)
        self.tweak.setRange(0, 1e9)
        self.tweak.setValue(dc.step)
        self.minus = QPushButton("−")
        self.plus = QPushButton("+")
        for b in (self.minus, self.plus):
            b.setFixedWidth(28)

        lay.addWidget(name, 0, 0)
        lay.addWidget(self.readback, 0, 1)
        lay.addWidget(units, 0, 2)
        lay.addWidget(self.setpoint, 0, 3)
        lay.addWidget(self.move_btn, 0, 4)
        lay.addWidget(self.stop_btn, 0, 5)
        lay.addWidget(QLabel("tweak"), 1, 2)
        lay.addWidget(self.tweak, 1, 3)
        lay.addWidget(self.minus, 1, 4)
        lay.addWidget(self.plus, 1, 5)

        self.move_btn.clicked.connect(self._move)
        self.stop_btn.clicked.connect(self._stop)
        self.setpoint.editingFinished.connect(lambda: None)
        self.minus.clicked.connect(lambda: self._tweak(-1))
        self.plus.clicked.connect(lambda: self._tweak(+1))

        if connected:
            try:
                self.setpoint.setValue(float(self.info.setpoint.get()))
            except Exception:  # noqa: BLE001
                pass
            self.info.readback.subscribe(self._cb, run=True)
        else:
            self.readback.setText("disconnected")
            self.readback.setStyleSheet("color:#c0392b;")
            for w in (self.setpoint, self.move_btn, self.stop_btn, self.tweak, self.minus, self.plus):
                w.setEnabled(False)

    def _cb(self, value=None, **kwargs):
        self._relay.value.emit(value)

    def _on_readback(self, value):
        try:
            self.readback.setText(f"{float(value):.4f}")
        except (TypeError, ValueError):
            self.readback.setText(str(value))

    def _move(self):
        target = self.setpoint.value()
        try:
            self.info.setpoint.put(target, wait=False)
        except Exception as exc:  # noqa: BLE001
            log.error("move %s failed: %s", self.dc.name, exc)

    def _tweak(self, sign):
        try:
            current = float(self.info.setpoint.get())
        except Exception:  # noqa: BLE001
            current = self.setpoint.value()
        target = current + sign * self.tweak.value()
        self.setpoint.setValue(target)
        self._move()

    def _stop(self):
        try:
            self.info.stop()
        except Exception as exc:  # noqa: BLE001
            log.error("stop %s failed: %s", self.dc.name, exc)


class MonitorRow(QWidget):
    def __init__(self, dev, dc: DeviceConfig, connected: bool, parent=None):
        super().__init__(parent)
        self.dev, self.dc = dev, dc
        self._relay = _Relay()
        self._relay.value.connect(self._on_value)
        lay = QGridLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        name = QLabel(f"<b>{dc.label}</b>")
        name.setToolTip(dc.pv)
        self.value = QLabel("---")
        self.value.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        self.value.setStyleSheet("font-family: monospace; font-size: 14px;")
        lay.addWidget(name, 0, 0)
        lay.addWidget(self.value, 0, 1)
        lay.addWidget(QLabel(dc.units), 0, 2)
        if connected:
            dev.subscribe(self._cb, run=True)
        else:
            self.value.setText("disconnected")
            self.value.setStyleSheet("color:#c0392b;")

    def _cb(self, value=None, **kwargs):
        self._relay.value.emit(value)

    def _on_value(self, value):
        try:
            self.value.setText(f"{float(value):.4f}")
        except (TypeError, ValueError):
            self.value.setText(str(value))


class DevicePanel(QScrollArea):
    def __init__(self, cfg: AppConfig, devices: dict, errors: dict[str, str], parent=None):
        super().__init__(parent)
        self.setWidgetResizable(True)
        body = QWidget()
        vbox = QVBoxLayout(body)

        pos_box = QGroupBox("Positioners")
        pos_lay = QVBoxLayout(pos_box)
        for dc in cfg.positioners:
            pos_lay.addWidget(PositionerRow(devices[dc.name], dc, dc.name not in errors))
        vbox.addWidget(pos_box)

        mon_box = QGroupBox("Detectors && monitors")
        mon_lay = QVBoxLayout(mon_box)
        for dc in cfg.detectors + cfg.monitors:
            mon_lay.addWidget(MonitorRow(devices[dc.name], dc, dc.name not in errors))
        vbox.addWidget(mon_box)

        if errors:
            err_box = QGroupBox("Connection problems")
            err_lay = QFormLayout(err_box)
            for name, msg in errors.items():
                lbl = QLabel(msg)
                lbl.setWordWrap(True)
                lbl.setStyleSheet("color:#c0392b;")
                err_lay.addRow(name, lbl)
            vbox.addWidget(err_box)
        vbox.addStretch(1)
        self.setWidget(body)
