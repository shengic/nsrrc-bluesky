"""Build ophyd devices from the configuration and describe them for the UI."""
from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Callable

from ophyd import EpicsMotor, EpicsSignal, EpicsSignalRO
from ophyd.signal import Signal

from .config import AppConfig, DeviceConfig

log = logging.getLogger(__name__)


@dataclass
class PositionerInfo:
    """Uniform access to a positioner for the GUI, regardless of ophyd class."""
    readback: Signal
    setpoint: Signal
    stop: Callable[[], None]
    units: str


def make_device(dc: DeviceConfig):
    if dc.type == "motor":
        return EpicsMotor(dc.pv, name=dc.name)
    if dc.type == "setpoint":
        if dc.readback_pv:
            return EpicsSignal(dc.readback_pv, write_pv=dc.pv, name=dc.name)
        return EpicsSignal(dc.pv, name=dc.name)
    if dc.type == "readback":
        return EpicsSignalRO(dc.pv, name=dc.name)
    raise ValueError(f"unknown device type {dc.type!r}")


def build_devices(cfg: AppConfig) -> dict[str, object]:
    return {dc.name: make_device(dc) for dc in cfg.devices}


def connect_devices(devices: dict[str, object], timeout: float) -> dict[str, str]:
    """Try to connect every device. Returns {name: error message} for failures."""
    errors: dict[str, str] = {}
    for name, dev in devices.items():
        try:
            dev.wait_for_connection(timeout=timeout)
        except Exception as exc:  # noqa: BLE001 - report and continue
            errors[name] = f"{type(exc).__name__}: {exc}"
            log.warning("device %s failed to connect: %s", name, errors[name])
    return errors


def positioner_info(dev, dc: DeviceConfig) -> PositionerInfo:
    if isinstance(dev, EpicsMotor):
        return PositionerInfo(
            readback=dev.user_readback,
            setpoint=dev.user_setpoint,
            stop=lambda: dev.stop(success=True),
            units=dc.units or (dev.motor_egu.get() if dev.connected else ""),
        )
    # EpicsSignal: read PV and write PV may differ; readback is the signal itself.
    def _stop():
        log.info("stop requested for %s (no stop field for a plain PV)", dc.name)

    return PositionerInfo(readback=dev, setpoint=dev, stop=_stop, units=dc.units)
