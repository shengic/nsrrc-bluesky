"""PV checker (`python -m nsrrc_bluesky --check`) against the simulated IOC."""
from pathlib import Path

from nsrrc_bluesky.check import ERROR, OK, WARN, check_config, format_report
from nsrrc_bluesky.config import AppConfig, DeviceConfig, load_config

ROOT = Path(__file__).resolve().parent.parent


def test_sim_config_all_ok(sim_ioc):
    cfg = load_config(ROOT / "config" / "devices.yaml")
    reports = check_config(cfg, timeout=5.0)
    assert {r.name: r.status for r in reports} == {n: OK for n in ("m1", "m2", "det", "det2", "counter")}
    m1 = reports[0].probes[0]
    assert (m1.rtyp, m1.units, m1.write_access) == ("ao", "mm", True)


def test_mistakes_are_reported(sim_ioc, tmp_path):
    cfg = AppConfig(data_dir=tmp_path, devices=[
        DeviceConfig(name="m1", type="motor", pv="TEST:m1"),          # ao, not a motor record
        DeviceConfig(name="x", type="readback", pv="TEST:m2"),        # output record as detector
        DeviceConfig(name="ghost", type="readback", pv="TEST:nope"),  # does not exist
    ])
    reports = {r.name: r for r in check_config(cfg, timeout=1.0)}
    assert reports["m1"].status == ERROR and "use type: setpoint" in reports["m1"].notes[0]
    assert reports["x"].status == WARN
    assert reports["ghost"].status == ERROR and not reports["ghost"].probes[0].connected
    assert "1 warning(s), 2 error(s)" in format_report(cfg, list(reports.values()))
