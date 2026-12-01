# Roadmap / open items

## Blocked on beamline information (owner: NSRRC)
- [ ] Beamline name and CA gateway / address list.
- [ ] PV list: motors (record type), detectors / scalers, shutters, monochromator.
- [ ] Required scan types (energy scan? mesh? time series? fly scan?).
- [ ] Data destination (local disk vs. network share) and retention.
- [ ] ML use case: which quantities/labels must be recorded per run.

## Next (no external input needed)
- [ ] 2-D heatmap view for `grid_scan` in `LivePlot` (pyqtgraph `ImageItem`).
- [ ] Incremental HDF5 writing during the run (avoid data loss on crash, big runs).
- [ ] Export selected run(s) from the browser to a single CSV / Parquet for ML.
- [ ] Baseline stream: record all positioners at start/end of each run (`SupplementalData`).
- [ ] Scan presets (save/load scan-panel settings as YAML).
- [ ] Per-device limits from config and soft-limit checks before a move.
- [ ] Config reload without restart; config validation CLI (`python -m nsrrc_bluesky --check`).

## Once PVs are known
- [ ] `scaler` device type with preset time; `area_detector` type with IOC-side HDF5.
- [ ] Energy / monochromator pseudo-positioner and `energy_scan` plan.
- [ ] Shutter / interlock status in the device panel; refuse scans when closed.
- [ ] Beamline config file `config/<beamline>.yaml` + a short operator guide.

## Later / optional
- [ ] `bluesky-queueserver` backend so multiple clients (UI, Jupyter) share one RunEngine.
- [ ] Persist documents to databroker/tiled in addition to files.
- [ ] Packaging for the beamline PC (conda-pack or installer), autostart.
- [ ] Git repository + CI running the test suite.
