"""Generate the screenshots used by docs/USER_MANUAL.pdf (offscreen, simulated IOC).

Usage (from repo root, conda env `bluesky`):
    python scripts/make_manual_screenshots.py
Writes PNGs to docs/img/ and real demo runs to the configured data_dir.
"""
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ["EPICS_CA_ADDR_LIST"] = "127.0.0.1"
os.environ["EPICS_CA_AUTO_ADDR_LIST"] = "NO"
OUT = ROOT / "docs" / "img"
OUT.mkdir(exist_ok=True)

ioc = subprocess.Popen(["softIoc", "-d", str(ROOT / "config" / "sim_ioc.db")],
                       stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1.5)
try:
    from PySide6.QtCore import QEventLoop, QTimer
    from PySide6.QtWidgets import QApplication
    from nsrrc_bluesky.config import load_config
    from nsrrc_bluesky.devices import build_devices, connect_devices
    from nsrrc_bluesky.ui.main_window import MainWindow

    app = QApplication([])
    app.setStyle("Fusion")

    def pump(ms):
        loop = QEventLoop(); QTimer.singleShot(ms, loop.quit); loop.exec()

    def shot(widget, name):
        pump(200)
        widget.grab().save(str(OUT / f"{name}.png"))
        print("wrote", name)

    cfg = load_config(ROOT / "config" / "devices.yaml")
    devices = build_devices(cfg)
    errors = connect_devices(devices, 5.0)
    assert not errors, errors
    for n, v in (("m1", 0.0), ("m2", 0.0)):
        devices[n].put(v)

    win = MainWindow(cfg, devices, errors)
    win.resize(1800, 950)
    win.show()
    assert win.worker.wait_ready(10)
    pump(800)
    sp = win.scan_panel
    shot(win, "01_main_window")
    shot(win.device_panel, "02_device_panel")

    # 1D scan
    sp.plan_type.setCurrentIndex(1)
    sp.scan_start.setValue(-5); sp.scan_stop.setValue(5); sp.scan_num.setValue(21)
    sp.md_sample.setText("demo sample"); sp.md_user.setText("operator")
    sp.md_comment.setText("1D scan from the user manual")
    shot(sp, "03_scan_panel_1d")
    sp.run_btn.click()
    t0 = time.time()
    while win.worker.state != "idle" or win.live_table.rowCount() < 21:
        pump(100); assert time.time() - t0 < 60
    pump(400)
    win.tabs.setCurrentIndex(0); shot(win, "04_live_plot_1d")
    win.tabs.setCurrentIndex(1); shot(win.live_table, "05_live_table")

    # 2D grid
    sp.plan_type.setCurrentIndex(3)
    sp.g_s0.setValue(-4); sp.g_s1.setValue(4); sp.g_sn.setValue(9)
    sp.g_f0.setValue(-4); sp.g_f1.setValue(4); sp.g_fn.setValue(9)
    sp.md_comment.setText("2D grid from the user manual")
    shot(sp, "06_scan_panel_grid")
    sp.run_btn.click()
    t0 = time.time()
    while win.worker.state != "idle" or win.live_table.rowCount() < 81:
        pump(100); assert time.time() - t0 < 120
    pump(400)
    win.tabs.setCurrentIndex(0)
    win.live_plot.x_combo.setCurrentText("seq_num")
    shot(win, "08_live_plot_grid")

    # pause / resume on a slow count (the sim grid is too fast to pause)
    sp.plan_type.setCurrentIndex(0)
    sp.count_num.setValue(20); sp.count_delay.setValue(0.5)
    sp.md_comment.setText("time series, paused and resumed")
    sp.run_btn.click()
    t0 = time.time()
    while win.worker.state != "running":
        pump(50); assert time.time() - t0 < 10
    pump(1800)
    win.worker.request_pause()
    t0 = time.time()
    while win.worker.state != "paused":
        pump(50); assert time.time() - t0 < 10
    pump(300)
    shot(sp, "07_scan_panel_paused")
    win.worker.resume()
    t0 = time.time()
    while win.worker.state != "idle":
        pump(100); assert time.time() - t0 < 60
    pump(400)

    # saved runs browser
    win.tabs.setCurrentIndex(2)
    win.browser.refresh(); pump(200)
    win.browser.table.selectRow(1)
    pump(300)
    shot(win, "09_saved_runs")
    print("last run:", win.writer.last_run_dir)
    win.close(); pump(300)
finally:
    ioc.terminate(); ioc.wait(5)
