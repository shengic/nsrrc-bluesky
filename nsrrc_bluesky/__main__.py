"""Entry point: python -m nsrrc_bluesky [--config config/devices.yaml]"""
from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path


def main(argv=None):
    parser = argparse.ArgumentParser(description="NSRRC Bluesky control UI")
    parser.add_argument("--config", default=str(Path(__file__).resolve().parent.parent / "config" / "devices.yaml"))
    parser.add_argument("--log-level", default="INFO")
    parser.add_argument("--sim-ioc", action="store_true",
                        help="also start the simulated IOC (config/sim_ioc.db) and stop it on exit")
    parser.add_argument("--check", action="store_true",
                        help="check every PV in the config (connects? right type?) and exit; no UI")
    args = parser.parse_args(argv)
    logging.basicConfig(level=args.log_level, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

    from .config import apply_epics_environment, load_config
    cfg = load_config(args.config)
    apply_epics_environment(cfg)          # before ophyd / pyepics import

    ioc = None
    if args.sim_ioc:
        ioc = _start_sim_ioc()

    if args.check:
        from .check import run_check     # imports pyepics: only after the CA environment is set
        try:
            return run_check(cfg)
        finally:
            if ioc is not None:
                ioc.terminate()
                ioc.wait(5)

    from PySide6.QtWidgets import QApplication
    from .devices import build_devices, connect_devices
    from .ui.main_window import MainWindow

    app = QApplication(sys.argv)
    app.setApplicationName("nsrrc-bluesky")
    devices = build_devices(cfg)
    errors = connect_devices(devices, cfg.connect_timeout)
    win = MainWindow(cfg, devices, errors)
    win.show()
    try:
        return app.exec()
    finally:
        if ioc is not None:
            ioc.terminate()
            ioc.wait(5)


def _start_sim_ioc():
    """Run softIoc with the simulated database; stdin is kept open or it would exit."""
    import shutil
    import subprocess
    import time

    if shutil.which("softIoc") is None:
        raise SystemExit("softIoc not found on PATH; activate the 'bluesky' conda env")
    db = Path(__file__).resolve().parent.parent / "config" / "sim_ioc.db"
    proc = subprocess.Popen(["softIoc", "-d", str(db)], stdin=subprocess.PIPE,
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(1.5)
    if proc.poll() is not None:
        raise SystemExit("simulated IOC failed to start")
    logging.getLogger(__name__).info("simulated IOC started (pid %s)", proc.pid)
    return proc


if __name__ == "__main__":
    sys.exit(main())
