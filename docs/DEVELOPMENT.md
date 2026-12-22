# Development guide

## Setup
```bash
conda env create -f environment.yml   # first time only (see docs/SETUP.md)
conda activate bluesky
cd ~/nsrrc-bluesky
pip install -e .                  # optional: gives the `nsrrc-bluesky` console command
```
Key versions verified 2026-12-01: Python 3.11, bluesky 1.16, ophyd 1.11, ophyd-async 0.21,
pyepics 3.5.10, databroker 2.0, tiled 0.2, PySide6 6.12, pyqtgraph 0.14, EPICS Base 7.0.10.

## Run
| Purpose                              | Command                                             |
|--------------------------------------|-----------------------------------------------------|
| Dev: simulator + UI in one command   | `./start.sh`  or  `python -m nsrrc_bluesky --sim-ioc` |
| Beamline (IOCs already running)      | `python -m nsrrc_bluesky --config config/<bl>.yaml` |
| Simulator alone (separate terminal)  | `scripts/run_sim_ioc.sh`                            |
| Verbose logging                      | add `--log-level DEBUG`                             |

Manual PV checks against the simulator:
```bash
export EPICS_CA_ADDR_LIST=127.0.0.1 EPICS_CA_AUTO_ADDR_LIST=NO
caget TEST:m1 TEST:det ; caput TEST:m1 1.5 ; camonitor TEST:counter
```

## Test
```bash
python -m pytest tests -q
```
Run inside `conda activate bluesky`: the activation puts `softIoc` on PATH; without it the
EPICS tests are skipped, not failed.

Beamline 44A: devices and plans to build are planned in `docs/44A_PV_MAP.md`; current state in
`docs/STATUS.md`.
- `tests/conftest.py` starts a soft IOC on `config/sim_ioc.db` for the session and forces
  `QT_QPA_PLATFORM=offscreen` and CA to localhost.
- `test_writer_and_plans.py`: no EPICS, uses `ophyd.sim`; covers plans + `RunWriter`.
- `test_epics_and_ui.py`: full app over CA; runs a scan from the ScanPanel, checks live table,
  files on disk, pause/resume.
- Visual check without a display: build `MainWindow`, pump the event loop, `win.grab().save()`.

## Coding conventions
- Python ≥3.10 syntax, type hints, `from __future__ import annotations`.
- Logging via `logging.getLogger(__name__)`; user-facing lines go through
  `MainWindow.log_line` (also logged).
- Broad `except Exception` only at boundaries (callbacks, device connect, file writing) and
  always logged.
- Widgets never block: no `time.sleep`, no `wait_for_connection` in the GUI thread after
  startup.
- Keep `config/devices.yaml` runnable against the simulator; put real-beamline configs in
  separate files (`config/bl07a.yaml`, …) and never commit credentials or private addresses
  you are not allowed to share.

## Adding things
**Device type**: `config.VALID_TYPES` → `devices.make_device()` →
`devices.positioner_info()` (if movable) → `docs/DEVICES.md` → test.

**Plan**: factory in `plans.py` → ScanPanel page + `_run()` branch → test with `ophyd.sim`.

**Document consumer** (new live view): implement `__call__(name, doc)`, connect to
`worker.document` in `MainWindow._on_document`.

**File format**: extend `RunWriter._write()`; keep `primary.csv` flat and scalar-only.

## Release checklist
1. `python -m pytest tests -q` green.
2. `./start.sh`, run a count, a 1D scan, a 2D grid, pause/resume once.
3. Open the newest run in the *Saved runs* tab.
4. Update `CHANGELOG.md`; bump `version` in `pyproject.toml` and `nsrrc_bluesky/__init__.py`.
