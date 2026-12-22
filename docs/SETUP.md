# Setup and command-line guide

How to install the NSRRC Bluesky UI, set up its environment, configure it for a beamline and
start it from the command line. For how to use the screens (moving motors, running scans,
browsing saved runs), see `docs/USER_MANUAL.pdf`.

---

## 1. Requirements

| Item | Notes |
|---|---|
| Linux, or Windows 11 with WSL2 | On WSL2 the window is shown through WSLg (built into Windows 11). |
| Conda | [Miniforge](https://github.com/conda-forge/miniforge) is recommended. Everything comes from the `conda-forge` channel. |
| git | To get the code. |
| Network access to the beamline IOCs | Only needed at the beamline. The simulator runs on your own machine. |

You don't need to install EPICS separately. EPICS Base (`softIoc`, `caget`, `caput`,
`camonitor`) is installed into the conda environment.

---

## 2. One-time installation

```bash
# 1. Get the code
git clone https://github.com/shengic/nsrrc-bluesky.git
cd nsrrc-bluesky

# 2. Create the conda environment "bluesky" (Python 3.11 + EPICS Base + Bluesky + Qt)
conda env create -f environment.yml

# 3. Activate it and install the package (adds the `nsrrc-bluesky` command)
conda activate bluesky
pip install -e .
```

### Check the installation

```bash
conda activate bluesky
which softIoc caget            # both should point inside .../envs/bluesky/
python -c "import bluesky, ophyd, PySide6; print('ok')"
python -m pytest tests -q      # should end with "passed"; starts its own simulator
```

On WSL2, also check that a display is available:

```bash
echo $WAYLAND_DISPLAY $DISPLAY # at least one should be set
```

If no window appears, run `export QT_QPA_PLATFORM=xcb` first.

### Updating later

```bash
cd nsrrc-bluesky
git pull
conda activate bluesky
conda env update -f environment.yml   # only needed if environment.yml changed
```

---

## 3. Environment: what to do in every new terminal

```bash
conda activate bluesky
cd ~/nsrrc-bluesky          # or wherever you cloned it
```

That's all you need. **Don't export the EPICS variables yourself before starting the UI.**
The UI reads the Channel Access settings from the config file (section 4) and sets
`EPICS_CA_ADDR_LIST` / `EPICS_CA_AUTO_ADDR_LIST` before it connects.

You do need to export them yourself when you use `caget`/`caput` by hand:

```bash
# simulator (local machine)
export EPICS_CA_ADDR_LIST=127.0.0.1 EPICS_CA_AUTO_ADDR_LIST=NO
caget TEST:m1 TEST:det

# beamline: use the same address as ca_addr_list in your config file
export EPICS_CA_ADDR_LIST=<gateway-or-broadcast-address> EPICS_CA_AUTO_ADDR_LIST=NO
caget <some-PV>
```

---

## 4. Initial configuration

All settings are in one YAML file. The default `config/devices.yaml` points at the
simulator and works as installed.

### For a beamline

Keep the simulator file unchanged, and make your own copy for the beamline:

```bash
cp config/devices.yaml config/bl07a.yaml     # use your beamline's name
```

Edit the copy:

```yaml
beamline: BL07A                 # shown in the window title and saved with every run
epics:
  ca_addr_list: "10.1.1.255"    # CA gateway or subnet broadcast address of the beamline
  ca_auto_addr_list: false
data_dir: /data/bl07a/bluesky   # where runs are saved (absolute path recommended)
connect_timeout: 5.0            # seconds to wait for each device at start-up

devices:
  - {name: theta, label: Theta, type: motor,    pv: BL07A:m1, step: 0.01}
  - {name: i0,    label: I0,    type: readback, pv: BL07A:scaler1.S2}
```

| `type` | Use for | Shown as |
|---|---|---|
| `motor` | EPICS motor record (give the prefix without the field, e.g. `BL07A:m1`) | positioner: move / stop / tweak |
| `setpoint` | any writable PV (optional separate `readback_pv`) | positioner |
| `readback` | read-only PV | detector; with `kind: monitor` it is only displayed, not recorded |

Full reference: `docs/DEVICES.md`.

**Notes**
- A relative `data_dir` (for example `./data`) is resolved against the repo folder when the
  file is in `config/`, otherwise against the folder that holds the YAML file.
- On WSL2, CA broadcast doesn't reach the beamline network. Set `ca_addr_list` to the
  gateway or IOC host address, and keep `ca_auto_addr_list: false`.
- Start from `config/beamline_template.yaml`; `docs/PV_CHECKLIST.md` lists what to ask for.
- **Beamline 44A**: `config/44a.yaml` already exists. On the Ubuntu machine on the 44A network
  it uses CA broadcast (`ca_auto_addr_list: true`); if PVs don't connect, set `ca_addr_list`.
- Before starting the UI, check the whole file (read-only, nothing is moved):
  `python -m nsrrc_bluesky --config config/bl07a.yaml --check`

---

## 5. Starting the UI: command lines

Activate the environment first (section 3), and run these from the repo folder.

| What you want | Command |
|---|---|
| **Try it with the simulator** (no beamline needed) | `./start.sh` |
| Same thing, written out | `python -m nsrrc_bluesky --sim-ioc` |
| **At the beamline** (IOCs already running) | `python -m nsrrc_bluesky --config config/bl07a.yaml` |
| Same, using the installed command | `nsrrc-bluesky --config config/bl07a.yaml` |
| More detail in the log (for troubleshooting) | add `--log-level DEBUG` |
| Check all PVs in a config, no UI | `python -m nsrrc_bluesky --config config/bl07a.yaml --check` |
| Show all options | `python -m nsrrc_bluesky --help` |
| Run the simulator alone, in its own terminal | `scripts/run_sim_ioc.sh` (Ctrl+C stops it) |

### Options

| Option | Default | Meaning |
|---|---|---|
| `--config PATH` | `config/devices.yaml` (simulator) | Device / EPICS / data-folder configuration to use. |
| `--sim-ioc` | off | Also start the simulated IOC (`config/sim_ioc.db`) and stop it when the UI closes. **Development only.** Don't use it at the beamline. |
| `--check` | off | Check every PV in the config (connects? right type? writable?), print a report and exit. Reads only. Exit code 1 if any error. |
| `--log-level LEVEL` | `INFO` | `DEBUG`, `INFO`, `WARNING` or `ERROR`. Messages go to the terminal. The Log panel in the window shows user-level messages. |

`./start.sh` activates the `bluesky` environment and runs
`python -m nsrrc_bluesky --sim-ioc`. Any extra options are passed through, for example
`./start.sh --log-level DEBUG`.

### What you should see

The window opens with the Devices panel on the left, the plot / table / saved-run tabs in
the middle, and the Scan panel on the right. If a device couldn't connect, the Log panel
lists it. See `docs/TROUBLESHOOTING.md`.

---

## 6. Closing the UI properly

- Click **Exit** (bottom-right corner), use **File → Quit**, or press **Ctrl+Q**.
- If a scan is still running you'll be asked to confirm.
- With `--sim-ioc`, the simulator is stopped automatically.

**Don't press Ctrl+Z in the terminal.** It only suspends the program. The process and the
simulator stay running, and they can block the next start. If the program is stuck, press
**Ctrl+C** in its terminal.

### Cleaning up a left-over window or simulator

```bash
pgrep -af nsrrc_bluesky        # find a left-over UI process
kill <PID>                     # ask it to stop
kill -9 <PID>                  # if it doesn't stop (needed for a suspended process, state "T")
pkill -x softIoc               # remove a left-over simulator
```

`caRepeater` is a normal EPICS helper. You can leave it running.

---

## 7. Where the data goes

Each run is saved under `data_dir` in a dated folder:

```
<data_dir>/2026-12-08/scan00012_3f1a9c0e/
  run.h5  primary.csv  start.json  stop.json  documents.jsonl
```

The **Saved runs** tab shows the same folder (the path appears next to *Refresh*).
File contents and how to load them in Python: `docs/DATA_FORMAT.md`.

---

## 8. Quick reference

```bash
# every new terminal
conda activate bluesky && cd ~/nsrrc-bluesky

# simulator
./start.sh

# beamline
python -m nsrrc_bluesky --config config/bl07a.yaml

# check a PV by hand
export EPICS_CA_ADDR_LIST=<address> EPICS_CA_AUTO_ADDR_LIST=NO; caget <PV>

# self-test
python -m pytest tests -q

# clean up left-overs
pgrep -af nsrrc_bluesky; pkill -x softIoc
```
