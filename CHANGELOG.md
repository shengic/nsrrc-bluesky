# Changelog

## 0.1.0 — 2026-12-01
Initial version, developed and tested against a simulated IOC.
- YAML device configuration (`motor`, `setpoint`, `readback`; kinds positioner/detector/monitor).
- PySide6 UI: device panel (readback, move, stop, tweak), scan panel (count, 1-D scan,
  1-D relative scan, 2-D grid), RunEngine controls (run/pause/resume/stop/abort), live plot,
  live table, saved-run browser, log dock.
- RunEngine worker thread with Qt-signal document relay.
- `RunWriter`: per-run HDF5 + CSV + start/stop JSON + full documents JSONL.
- `--sim-ioc` flag and `start.sh` to launch simulator + UI with one command.
- Tests: plans/writer (ophyd.sim) and end-to-end UI over Channel Access (offscreen).
