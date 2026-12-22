# Roadmap / open items

## Blocked on beamline information (owner: NSRRC)
- [x] Beamline name: **TPS 44A**.
- [ ] CA gateway / address list (may not be needed on the Ubuntu machine on the 44A network).
- [x] PV list: names received (`config/pvlists/44a-dbl-all.txt`, interpreted in `docs/44A_PV_MAP.md`).
- [ ] Record types: confirm with `--check` on the 44A Ubuntu machine.
- [ ] Counter01/02 channel map (I0 / It / Iref / fluorescence); which axes users may move.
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
- [ ] Config reload without restart.
- [x] PV/config check CLI: `python -m nsrrc_bluesky --check`.
- [ ] `--check`: connect all PVs in parallel (now one at a time: minutes when unreachable).

## Once PVs are known
- [ ] `counter` device type for `44a:Counter01/02` (preset time, start, read CH0–7); `area_detector` type.
- [ ] Energy (`44a:QMono:Energy`) positioner and `energy_scan` plan (XAS regions).
- [ ] Slit device + `slit_scan` / blade-current centring; mirror pitch optimisation; beam-on-screen camera.
- [ ] Temperature series (Cryostation / e3k), HV ramp (iseg), optics presets (CM/TFM Pos1–4).
- [ ] Injection (`TPSBL:InjLongGateOn`) and vacuum suspenders.
- [ ] Shutter / interlock status in the device panel; refuse scans when closed.
- [ ] Beamline config file: draft `config/44a.yaml` exists; finish after `--check` + a short operator guide.

## Later / optional
- [ ] `bluesky-queueserver` backend so multiple clients (UI, Jupyter) share one RunEngine.
- [ ] Persist documents to databroker/tiled in addition to files.
- [ ] Packaging for the beamline PC (conda-pack or installer), autostart.
- [x] Git repository (GitHub).
- [ ] CI running the test suite.
- [ ] Install on the 44A Ubuntu machine.
