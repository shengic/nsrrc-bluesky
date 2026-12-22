# Troubleshooting

| Symptom | Cause / fix |
|---|---|
| Device panel shows **disconnected**, log says `could not connect within 5.0-second timeout` | IOC not running, wrong PV, or CA address. Check `caget <PV>` with the same `EPICS_CA_ADDR_LIST`. For the simulator start with `--sim-ioc` or `scripts/run_sim_ioc.sh`. |
| `softIoc` exits immediately when started in the background | It quits when stdin closes. Use `(sleep 36000 \| scripts/run_sim_ioc.sh &)` or `--sim-ioc`. |
| `CA.Client.Exception … Virtual circuit disconnect` printed at exit | Harmless: the simulator was terminated while the UI was still connected. |
| Beamline PVs unreachable from WSL2 | WSL2 is behind NAT; UDP broadcast does not cross it. Set `ca_addr_list` to the CA gateway / IOC host address with `ca_auto_addr_list: false`. |
| Run/Pause buttons stuck | Check the Log dock. The worker only accepts `resume/stop/abort` while **paused**. If the engine is wedged, close and reopen the app (RE state is in-process only). |
| Live plot empty but table fills | The x-axis key is missing from the stream; choose another x in the combo. |
| `QThread: Destroyed while thread is still running` | Reintroduced `QThread` for the worker. The worker must use `threading.Thread` (see ARCHITECTURE). |
| Qt window does not appear on WSL2 | Ensure WSLg: `echo $WAYLAND_DISPLAY $DISPLAY` should be set. `QT_QPA_PLATFORM=xcb` as fallback. |
| Tests hang | A stale `softIoc` from a previous run holds the PVs: `pkill -x softIoc`. |
| `EpicsMotor` connect fails on simulator | Base softIoc has no motor record; use `type: setpoint` for `ao` PVs in the sim config. |
| `--check` takes minutes and every PV is `NOT CONNECTED` | The PVs are unreachable from this computer (e.g. 44A PVs from the WSL dev PC); each PV waits `connect_timeout`. Run it on the beamline machine, or fix `ca_addr_list`. Test with `caget <PV>` first. |
| Tests report `skipped` | `softIoc` is not on PATH: activate the env with `conda activate bluesky` (not just its python). |
