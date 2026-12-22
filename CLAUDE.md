# CLAUDE.md — project guide for AI-assisted development

Qt (PySide6) control / data-acquisition UI for NSRRC beamlines, built on Bluesky + ophyd
over EPICS Channel Access. Read `docs/ARCHITECTURE.md` before changing the engine or UI.

## Environment
- Always use the conda env `bluesky` (`conda activate bluesky`). Python 3.11. EPICS Base 7.0.9
  lives inside the env (`softIoc`, `caget`, `caput` on PATH).
- Run everything from the repo root. Package: `nsrrc_bluesky/`. Config: `config/devices.yaml`.
- Dev loop: `./start.sh` (sim IOC + UI) or `python -m nsrrc_bluesky --sim-ioc`.
- Tests: `python -m pytest tests -q` (starts its own soft IOC, Qt runs offscreen). Must stay green.

## Hard rules
- EPICS env vars (`EPICS_CA_ADDR_LIST`, `EPICS_CA_AUTO_ADDR_LIST`) must be set **before**
  ophyd/pyepics is imported. `__main__.py` does this via `apply_epics_environment()`; keep
  ophyd imports out of module top level in `__main__.py`.
- `EngineWorker` (QObject) must stay in the GUI thread; its loop runs on a plain
  `threading.Thread`. Do **not** `moveToThread` it: the loop blocks, so queued signals
  to a QThread would never be delivered (this bug was hit once already).
- ophyd/pyepics callbacks arrive on CA threads. Never touch widgets there; emit a Qt
  signal (see `_Relay` in `ui/device_panel.py`).
- Only `RunEngine.request_pause()` is thread-safe. `resume/stop/abort/halt` are executed by
  the worker thread while the engine is paused (`EngineWorker._control`).
- `softIoc` exits when stdin closes. When starting it from scripts keep stdin open
  (`stdin=subprocess.PIPE` or `sleep N | softIoc ...`).
- Never put beamline PV names, gateway addresses or user data into tests; tests use
  `config/sim_ioc.db` PVs (`TEST:*`) only.
- Data files under `data/` are user data; never delete them in scripts or tests
  (tests write to `tmp_path`).

## Where things live
| Concern                     | File                               |
|-----------------------------|------------------------------------|
| YAML → dataclasses          | `nsrrc_bluesky/config.py`          |
| ophyd device factory        | `nsrrc_bluesky/devices.py`         |
| RunEngine thread + commands | `nsrrc_bluesky/engine.py`          |
| plan factories              | `nsrrc_bluesky/plans.py`           |
| HDF5/CSV/JSON writer        | `nsrrc_bluesky/data/writer.py`     |
| widgets                     | `nsrrc_bluesky/ui/*.py`            |
| entry point / CLI flags     | `nsrrc_bluesky/__main__.py`        |

## Conventions
- Add a new device type: `config.VALID_TYPES` → `devices.make_device()` → (if positioner)
  `devices.positioner_info()` → document in `docs/DEVICES.md` → test in `tests/`.
- Add a new plan: factory in `plans.py` → page in `ui/scan_panel.py` (`_run()` builds the
  plan + description) → test in `tests/test_writer_and_plans.py` with `ophyd.sim` devices.
- Keep widgets dumb: they consume Bluesky documents via `__call__(name, doc)` so they can be
  tested without a GUI thread.
- Update `CHANGELOG.md` and, when scope changes, `docs/ROADMAP.md`.
- First real beamline is **TPS 44A**: record list `config/pvlists/44a-dbl-all.txt`, interpretation
  and planned devices/plans in `docs/44A_PV_MAP.md`, draft config `config/44a.yaml`, status in
  `docs/STATUS.md`. 44A PVs are unreachable from the WSL dev PC; live checks run on the Ubuntu
  machine on the 44A network. Gateway, channel map and scan types are still open (`docs/ROADMAP.md`).
