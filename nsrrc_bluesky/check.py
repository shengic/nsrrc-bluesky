"""Check a configuration against the live EPICS PVs without starting the UI.

    python -m nsrrc_bluesky --config config/<beamline>.yaml --check

For every device it reports whether each PV connects, the record type behind it, the current
value and units, and whether the configured ``type`` fits that record. Import this module
only after ``apply_epics_environment()`` (it imports pyepics).
"""
from __future__ import annotations

from dataclasses import dataclass, field

import epics

from .config import AppConfig, DeviceConfig

OK, WARN, ERROR = "ok", "warn", "error"


@dataclass
class PVProbe:
    pv: str
    connected: bool = False
    rtyp: str = ""            # record type, e.g. motor, ao, ai, calc, scaler
    value: object = None
    units: str = ""
    write_access: bool = False


@dataclass
class DeviceReport:
    name: str
    type: str
    kind: str
    probes: list[PVProbe] = field(default_factory=list)
    status: str = OK
    notes: list[str] = field(default_factory=list)

    def flag(self, level: str, note: str) -> None:
        self.notes.append(note)
        if level == ERROR or (level == WARN and self.status == OK):
            self.status = level


def _record_name(pv: str) -> str:
    return pv.split(".", 1)[0]


def probe(pvname: str, timeout: float) -> PVProbe:
    p = PVProbe(pvname)
    pv = epics.get_pv(pvname, connect=True, timeout=timeout)
    if not pv.connected:
        return p
    p.connected = True
    p.value = pv.get(timeout=timeout, use_monitor=False)
    p.write_access = bool(pv.write_access)
    ctrl = pv.get_ctrlvars(timeout=timeout) or {}
    p.units = str(ctrl.get("units") or "")
    rtyp = epics.caget(_record_name(pvname) + ".RTYP", timeout=timeout)
    p.rtyp = str(rtyp) if rtyp is not None else ""
    return p


def check_device(dc: DeviceConfig, timeout: float) -> DeviceReport:
    rep = DeviceReport(dc.name, dc.type, dc.kind)
    if dc.type == "motor":
        rep.probes = [probe(dc.pv + ".RBV", timeout), probe(dc.pv + ".VAL", timeout)]
        rtyp = probe(dc.pv + ".RTYP", timeout)
        if rtyp.connected and rtyp.value != "motor":
            rep.flag(ERROR, f"record type is {rtyp.value!r}, not a motor record: use type: setpoint")
        if "." in dc.pv:
            rep.flag(ERROR, "for type: motor give the record prefix without a field (e.g. BL:m1, not BL:m1.VAL)")
    else:
        rep.probes = [probe(dc.pv, timeout)]
        if dc.readback_pv:
            rep.probes.append(probe(dc.readback_pv, timeout))

    for p in rep.probes:
        if not p.connected:
            rep.flag(ERROR, f"{p.pv} did not connect (wrong name, IOC down, or CA address list)")
    main = rep.probes[0]
    if not main.connected:
        return rep

    if dc.type != "motor" and main.rtyp == "motor":
        rep.flag(WARN, "PV belongs to a motor record: type: motor (with the record prefix) gives Stop and limits")
    if main.rtyp == "scaler":
        rep.flag(WARN, "scaler channel: reading it does not start a count, so values may be stale; "
                       "a 'scaler' device type is needed (see docs/ROADMAP.md)")
    if dc.type == "setpoint" and not main.write_access:
        rep.flag(ERROR, f"{main.pv} is not writable from this computer (CA access security)")
    if dc.type == "readback" and main.rtyp in ("ao", "bo", "longout", "mbbo"):
        rep.flag(WARN, f"{main.rtyp} is an output record: if this is something you move, use type: setpoint")
    if dc.kind == "detector" and isinstance(main.value, str):
        rep.flag(WARN, f"value {main.value!r} is text, not a number; it cannot be plotted")
    return rep


def check_config(cfg: AppConfig, timeout: float | None = None) -> list[DeviceReport]:
    t = cfg.connect_timeout if timeout is None else timeout
    return [check_device(dc, t) for dc in cfg.devices]


def _fmt(v) -> str:
    if v is None:
        return "-"
    if isinstance(v, float):
        return f"{v:.6g}"
    s = str(v)
    return s if len(s) <= 18 else s[:15] + "..."


def format_report(cfg: AppConfig, reports: list[DeviceReport]) -> str:
    import os
    lines = [
        f"config   : {cfg.source}",
        f"beamline : {cfg.beamline}",
        f"CA       : EPICS_CA_ADDR_LIST={os.environ.get('EPICS_CA_ADDR_LIST', '(unset)')}  "
        f"EPICS_CA_AUTO_ADDR_LIST={os.environ.get('EPICS_CA_AUTO_ADDR_LIST', '(unset)')}",
        f"data_dir : {cfg.data_dir}  ({'exists' if cfg.data_dir.exists() else 'will be created'})",
        "",
        f"{'STATUS':6}  {'NAME':14} {'TYPE':9} {'KIND':10} {'PV':32} {'RTYP':8} {'VALUE':>18} UNITS",
    ]
    for r in reports:
        for i, p in enumerate(r.probes):
            head = f"{r.status.upper():6}  {r.name:14} {r.type:9} {r.kind:10}" if i == 0 else " " * 42
            val = _fmt(p.value) if p.connected else "NOT CONNECTED"
            lines.append(f"{head} {p.pv:32} {p.rtyp:8} {val:>18} {p.units}")
        for n in r.notes:
            lines.append(f"{'':8}-> {n}")
    n_err = sum(r.status == ERROR for r in reports)
    n_warn = sum(r.status == WARN for r in reports)
    lines += ["", f"{len(reports)} devices: {len(reports) - n_err - n_warn} ok, {n_warn} warning(s), {n_err} error(s)"]
    return "\n".join(lines)


def run_check(cfg: AppConfig) -> int:
    """Print the report; exit code 0 if no errors, 1 otherwise."""
    reports = check_config(cfg)
    print(format_report(cfg, reports))
    return 1 if any(r.status == ERROR for r in reports) else 0
