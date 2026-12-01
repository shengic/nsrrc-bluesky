"""End-to-end: soft IOC -> ophyd devices -> EngineWorker -> Qt widgets, offscreen."""
import time
from pathlib import Path

import pytest
from PySide6.QtCore import QEventLoop, QTimer
from PySide6.QtWidgets import QApplication

from nsrrc_bluesky.config import load_config
from nsrrc_bluesky.devices import build_devices, connect_devices

ROOT = Path(__file__).resolve().parent.parent


def _pump(ms):
    loop = QEventLoop()
    QTimer.singleShot(ms, loop.quit)
    loop.exec()


@pytest.fixture(scope="module")
def qapp():
    return QApplication.instance() or QApplication([])


def test_config_loads():
    cfg = load_config(ROOT / "config" / "devices.yaml")
    assert cfg.beamline == "SIM"
    assert [d.name for d in cfg.positioners] == ["m1", "m2"]
    assert [d.name for d in cfg.detectors] == ["det", "det2"]
    assert [d.name for d in cfg.monitors] == ["counter"]


def test_full_app_runs_scan(sim_ioc, qapp, tmp_path):
    from nsrrc_bluesky.ui.main_window import MainWindow

    cfg = load_config(ROOT / "config" / "devices.yaml")
    cfg.data_dir = tmp_path
    devices = build_devices(cfg)
    errors = connect_devices(devices, 5.0)
    assert errors == {}, errors

    win = MainWindow(cfg, devices, errors)
    win.show()
    assert win.worker.wait_ready(10)
    _pump(300)

    # device panel shows live readbacks
    from nsrrc_bluesky.ui.device_panel import PositionerRow
    row = win.device_panel.findChildren(PositionerRow)[0]
    assert row.readback.text() not in ("---", "disconnected")

    # run a 1D scan through the scan panel
    sp = win.scan_panel
    sp.plan_type.setCurrentIndex(1)
    sp.scan_start.setValue(-2); sp.scan_stop.setValue(2); sp.scan_num.setValue(5)
    sp.md_sample.setText("pytest")
    sp.run_btn.click()
    t0 = time.time()
    while win.worker.state != "idle" or win.live_table.rowCount() < 5:
        _pump(100)
        assert time.time() - t0 < 30, "scan did not finish"
    _pump(300)
    assert win.live_table.rowCount() == 5
    assert win.writer.last_run_dir is not None
    assert (win.writer.last_run_dir / "primary.csv").exists()
    assert abs(float(devices["m1"].get()) - 2.0) < 1e-6
    assert win.browser.table.rowCount() == 1

    # pause / resume on a slow count
    sp.plan_type.setCurrentIndex(0)
    sp.count_num.setValue(6); sp.count_delay.setValue(0.3)
    sp.run_btn.click()
    t0 = time.time()
    while win.worker.state != "running":
        _pump(50); assert time.time() - t0 < 10
    _pump(400)
    win.worker.request_pause()
    t0 = time.time()
    while win.worker.state != "paused":
        _pump(50); assert time.time() - t0 < 10
    _pump(300)   # let the queued state_changed signal reach the GUI
    assert not sp.run_btn.isEnabled() and sp.resume_btn.isEnabled()
    win.worker.resume()
    t0 = time.time()
    while win.worker.state != "idle":
        _pump(100); assert time.time() - t0 < 30
    _pump(300)
    # rewind on pause may repeat the interrupted point, so >= rather than ==
    assert win.live_table.rowCount() >= 6
    assert win.browser.table.rowCount() == 2

    win.worker.shutdown(); win.thread.join(3.0)
