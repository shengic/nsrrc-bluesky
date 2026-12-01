# Architecture

```
 ┌──────────────── GUI thread (Qt) ──────────────────────────────────────────────┐
 │ MainWindow                                                                    │
 │  ├─ DevicePanel   ← ophyd subscribe() callbacks (CA threads) → _Relay signal  │
 │  ├─ ScanPanel     → plan_requested(plan, desc) ──┐                            │
 │  ├─ LivePlot / LiveTable  ← document(name, doc)  │                            │
 │  ├─ RunBrowser    (reads data_dir)               │                            │
 │  └─ EngineWorker (QObject, lives here) ──────────┼── queue.Queue ──┐          │
 └──────────────────────────────────────────────────┼─────────────────┼──────────┘
                                                    ▼                 ▼
                       ┌──────── worker thread (threading.Thread) ─────────────┐
                       │ EngineWorker.run():                                   │
                       │   RE = RunEngine(md, context_managers=[],             │
                       │                  during_task=DuringTask())            │
                       │   loop: cmd = queue.get()                             │
                       │     "plan"   → RE(plan)      (blocks until done/pause)│
                       │     "resume" → RE.resume()  (only valid when paused)  │
                       │     "stop"/"abort"/"halt" likewise                    │
                       └──────────────┬───────────────────────────────────────┘
                                      │ RE callbacks (RE's own asyncio thread)
                                      ▼
                 document signal → GUI widgets        RunWriter → run.h5 / primary.csv / *.json
```

## Components

### `config.py`
`load_config()` turns `config/devices.yaml` into `AppConfig` / `DeviceConfig` dataclasses and
validates `type` / `kind`. `apply_epics_environment()` exports the CA env vars; it must run
before any ophyd import.

### `devices.py`
`make_device()` maps a `DeviceConfig` to an ophyd object (`EpicsMotor`, `EpicsSignal`,
`EpicsSignalRO`). `connect_devices()` connects everything with a timeout and returns a
`{name: error}` dict instead of raising, so the UI still opens when a PV is missing.
`positioner_info()` gives the GUI a uniform readback/setpoint/stop view of any positioner.

### `engine.py`
`EngineWorker` owns the RunEngine. Design constraints:
- The RunEngine is created **in the worker thread**; `context_managers=[]` because the SIGINT
  handler can only be installed on the main thread; `during_task=DuringTask()` so the worker
  never pumps Qt events.
- Commands go GUI → worker through a `queue.Queue`.
- Results go worker → GUI as Qt signals: `document`, `state_changed`, `plan_finished`,
  `message`. Because the QObject lives in the GUI thread, Qt queues these to the GUI loop
  whichever thread emits them.
- `request_pause()` is called directly from the GUI (thread-safe in Bluesky).
  `RE(plan)` returns / raises `RunEngineInterrupted` when paused; the worker then waits for
  `resume|stop|abort|halt` and calls it, which blocks again until the plan finishes.
- `scan_id` and `beamline` persist across sessions in `<data_dir>/.re_metadata`
  (`bluesky.utils.PersistentDict`).

### `data/writer.py`
`RunWriter` is a `CallbackBase` subscribed to the RunEngine. It buffers documents in memory and
writes the run directory when the `stop` document arrives. See `docs/DATA_FORMAT.md`.
Memory grows with the run; for very long runs (>1e5 points or image detectors) switch to
incremental HDF5 appends (roadmap).

### `plans.py`
Thin factories over `bluesky.plans` (`count`, `scan`, `rel_scan`, `grid_scan`,
`rel_grid_scan`). Metadata from the ScanPanel (`sample`, `user`, `comment`, `beamline`) is
passed as `md` and ends up in the start document.

### `ui/`
| Widget         | Input                           | Notes                                              |
|----------------|---------------------------------|----------------------------------------------------|
| `DevicePanel`  | ophyd subscriptions             | `PositionerRow` (move/stop/tweak), `MonitorRow`    |
| `ScanPanel`    | user                            | emits `plan_requested`; `set_state()` gates buttons |
| `LivePlot`     | documents                       | pyqtgraph; x-axis selectable; detectors as curves  |
| `LiveTable`    | documents                       | primary stream rows                                |
| `RunBrowser`   | `data_dir` (start.json files)   | replots `primary.csv`                              |
| `MainWindow`   | wires everything                | docks: Devices (L), Scan (R), Log (bottom)         |

Widgets that consume documents implement `__call__(name, doc)` so they can be driven in tests
without the engine.

## Threads summary
| Thread                 | Runs                                          | May touch widgets? |
|------------------------|-----------------------------------------------|--------------------|
| GUI (main)             | Qt event loop, all widgets, `request_pause`   | yes                |
| RunEngineWorker        | `EngineWorker.run()`, `RE(plan)`              | no                 |
| RE asyncio thread      | plan execution, callbacks (`RunWriter`, emit) | no                 |
| pyepics CA threads     | ophyd `subscribe` callbacks                   | no                 |
