# NSRRC Bluesky UI

Qt (PySide6) desktop application for controlling beamline devices and acquiring data
with [Bluesky](https://blueskyproject.io) and ophyd over EPICS Channel Access.
Devices are described in a YAML file, so real beamline PVs can be dropped in later
without code changes. Every run is saved as HDF5 + CSV + raw Bluesky documents for
later analysis and machine learning.

## Quick start (simulated beamline)

First-time installation: see `docs/SETUP.md` (`conda env create -f environment.yml`).

```bash
conda activate bluesky
python -m nsrrc_bluesky --sim-ioc      # starts the simulated IOC + the UI in one go
```

`--sim-ioc` is only for development; at the beamline the IOCs already run, so just
`python -m nsrrc_bluesky` (optionally `--config path/to/beamline.yaml`).
To run the simulator separately instead: `scripts/run_sim_ioc.sh` in another terminal
(softIoc exits if stdin closes, so background it as `(sleep 36000 | scripts/run_sim_ioc.sh &)`).

## Beamline 44A (first real beamline)

- `config/44a.yaml`: draft config (sample stages, mono energy, slits, counters, monitors)
- `config/pvlists/44a-dbl-all.txt`: full 44A record list
- `docs/44A_PV_MAP.md`: what the PVs are, and the planned devices/plans
- `docs/STATUS.md`: current status and next steps

Check a config against the live PVs before using it (read-only, nothing moves):
```bash
python -m nsrrc_bluesky --config config/44a.yaml --check
```

## Configure real devices

Edit `config/devices.yaml`:

```yaml
beamline: BL07A
epics:
  ca_addr_list: "10.1.1.255"      # beamline CA gateway / broadcast address
  ca_auto_addr_list: false
data_dir: /data/bl07a/bluesky
devices:
  - {name: theta, label: Theta, type: motor,    pv: BL07A:m1, step: 0.01}
  - {name: i0,    label: I0,    type: readback, pv: BL07A:scaler1.S2}
```

| type       | ophyd class     | role in UI                      |
|------------|-----------------|---------------------------------|
| `motor`    | `EpicsMotor`    | positioner (move / stop / tweak)|
| `setpoint` | `EpicsSignal`   | positioner (writable PV)        |
| `readback` | `EpicsSignalRO` | detector (or `kind: monitor`)   |

## Data layout

```
data/2026-12-01/scan00012_3f1a9c0e/
  run.h5           every stream as datasets; start/stop docs in attrs
  primary.csv      flat table of the primary stream (for pandas / ML)
  start.json       run metadata (plan, motors, detectors, sample, user, comment)
  stop.json
  documents.jsonl  all Bluesky documents in order (full provenance, replay)
```

```python
import pandas as pd, h5py
df = pd.read_csv("data/2026-12-01/scan00012_3f1a9c0e/primary.csv")
with h5py.File("data/2026-12-01/scan00012_3f1a9c0e/run.h5") as h5:
    det = h5["primary/det"][...]
```

## Architecture

- `nsrrc_bluesky/config.py`  – YAML → `AppConfig` / `DeviceConfig`
- `nsrrc_bluesky/devices.py` – builds ophyd devices, connects them, reports failures
- `nsrrc_bluesky/engine.py`  – `EngineWorker`: RunEngine on its own worker thread, commands in
  via a queue, documents out as Qt signals (pause is thread-safe; resume/stop/abort are
  executed by the worker while the engine is paused)
- `nsrrc_bluesky/data/writer.py` – `RunWriter` callback (HDF5/CSV/JSON)
- `nsrrc_bluesky/plans.py`   – count, 1D scan, relative scan, 2D grid
- `nsrrc_bluesky/ui/`        – device panel, scan panel, live plot (pyqtgraph), live table,
  saved-run browser, main window

## Documentation
- `docs/SETUP.md` — installation, environment, configuration and command lines (start here)
- `docs/USER_MANUAL.pdf` — operator / user manual with screenshots
  (rebuild: `python scripts/make_manual_screenshots.py && python scripts/build_manual.py`)
- `CLAUDE.md` — rules and conventions for (AI-assisted) development
- `docs/ARCHITECTURE.md` — threads, components, data flow
- `docs/DEVELOPMENT.md` — setup, run, test, how to add devices/plans
- `docs/DEVICES.md` — YAML device configuration reference
- `docs/DATA_FORMAT.md` — what is written per run and how to read it
- `docs/TROUBLESHOOTING.md`
- `docs/ROADMAP.md` — open items, incl. what is still needed from the beamline
- `docs/STATUS.md` — current status, short report, next steps
- `docs/PV_CHECKLIST.md` — what to collect from the beamline together with the PV names
- `docs/44A_PV_MAP.md` — beamline 44A PV families and planned subroutines
- `CHANGELOG.md`

## Tests

```bash
python -m pytest tests -q        # starts its own soft IOC; Qt runs offscreen
```
