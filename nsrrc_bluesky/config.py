"""Load the YAML configuration describing EPICS settings and devices."""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

import yaml

VALID_TYPES = {"motor", "setpoint", "readback"}
VALID_KINDS = {"positioner", "detector", "monitor"}


@dataclass
class DeviceConfig:
    name: str
    pv: str
    type: str = "readback"
    label: str | None = None
    units: str = ""
    step: float = 1.0
    readback_pv: str | None = None
    kind: str | None = None  # positioner | detector | monitor

    def __post_init__(self):
        if self.type not in VALID_TYPES:
            raise ValueError(f"device {self.name!r}: unknown type {self.type!r}; expected one of {sorted(VALID_TYPES)}")
        if self.kind is None:
            self.kind = "positioner" if self.type in ("motor", "setpoint") else "detector"
        if self.kind not in VALID_KINDS:
            raise ValueError(f"device {self.name!r}: unknown kind {self.kind!r}")
        if self.label is None:
            self.label = self.name


@dataclass
class AppConfig:
    beamline: str = "SIM"
    data_dir: Path = Path("./data")
    connect_timeout: float = 5.0
    ca_addr_list: str | None = None
    ca_auto_addr_list: bool | None = None
    devices: list[DeviceConfig] = field(default_factory=list)
    source: Path | None = None

    @property
    def positioners(self) -> list[DeviceConfig]:
        return [d for d in self.devices if d.kind == "positioner"]

    @property
    def detectors(self) -> list[DeviceConfig]:
        return [d for d in self.devices if d.kind == "detector"]

    @property
    def monitors(self) -> list[DeviceConfig]:
        return [d for d in self.devices if d.kind == "monitor"]


def load_config(path: str | os.PathLike) -> AppConfig:
    path = Path(path)
    with open(path) as fh:
        raw = yaml.safe_load(fh) or {}
    epics = raw.get("epics") or {}
    devices = [DeviceConfig(**d) for d in raw.get("devices", [])]
    names = [d.name for d in devices]
    dupes = {n for n in names if names.count(n) > 1}
    if dupes:
        raise ValueError(f"duplicate device names in config: {sorted(dupes)}")
    data_dir = Path(raw.get("data_dir", "./data"))
    if not data_dir.is_absolute():
        data_dir = (path.parent.parent / data_dir).resolve() if path.parent.name == "config" else (path.parent / data_dir).resolve()
    return AppConfig(
        beamline=str(raw.get("beamline", "SIM")),
        data_dir=data_dir,
        connect_timeout=float(raw.get("connect_timeout", 5.0)),
        ca_addr_list=epics.get("ca_addr_list"),
        ca_auto_addr_list=epics.get("ca_auto_addr_list"),
        devices=devices,
        source=path.resolve(),
    )


def apply_epics_environment(cfg: AppConfig) -> None:
    """Set EPICS CA environment variables. Must run before ophyd/pyepics are imported."""
    if cfg.ca_addr_list:
        os.environ["EPICS_CA_ADDR_LIST"] = str(cfg.ca_addr_list)
    if cfg.ca_auto_addr_list is not None:
        os.environ["EPICS_CA_AUTO_ADDR_LIST"] = "YES" if cfg.ca_auto_addr_list else "NO"
