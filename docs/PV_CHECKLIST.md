# PV intake checklist

What to collect together with the PV names, and what to do once you have them.
The UI only needs one YAML file (`config/<beamline>.yaml`), but a list of names alone isn't
enough to fill it in correctly.

## 0. Format to request (any format is fine; this one is easiest)

A plain table with one row per item. Excel, CSV or an email table all work:

```
PV name            hardware name        role
BL07A:m1           Sample X             move
BL07A:m2           Sample Y             move
BL07A:scaler1.S2   I0 ion chamber       measure
SR:Current         Ring current         watch
```

- **PV name**: for a motor record, the prefix without `.VAL` / `.RBV`.
- **hardware name**: becomes the label in the UI.
- **role**: `move` (positioner), `measure` (recorded at every scan point), `watch` (shown
  live only). This can't be read from the PV, so it has to come from the beamline.
  Record types, units and write access are read from the live PVs by `--check`.

## 1. Questions to ask (fill in the answers)

### Network
| Question | Why | Answer |
|---|---|---|
| Beamline name (e.g. BL07A)? | window title, saved in every run | |
| CA gateway or IOC host address(es) the beamline PC/WSL should use? | `epics.ca_addr_list`; WSL2 can't use broadcast | |
| Are the PVs writable from our computer, or read-only through the gateway? | moving motors needs write access | |
| Where should data be saved (local disk or network share)? Path? | `data_dir` | |

### For every PV
| Question | Why |
|---|---|
| Is it something you **move** (positioner), something you **measure at each point** (detector), or something you **only watch** (monitor, e.g. ring current)? | decides `type` / `kind` |
| For motors: is it an **EPICS motor record**? Give the record prefix (e.g. `BL07A:m1`), not `.VAL`/`.RBV`. | `type: motor` gives Stop, limits, units |
| For setpoints: is there a **separate readback PV**? | `readback_pv` |
| Units, and a sensible **tweak step**? | display and the ± buttons |
| Safe range / limits? Anything that must **never** be moved? | leave dangerous axes out of the config |
| A short name and a human-readable label? | `name` becomes the column in data files |

### Detectors (the important one)
| Question | Why |
|---|---|
| Are the detectors **scaler channels** (e.g. `...scaler1.S2`)? Which scaler record, which channel is which? Count time? | a scaler only updates when it counts; the UI doesn't trigger counts yet, so this needs a new `scaler` device type before real scans |
| Any **area detector / camera** (areaDetector prefix)? | needs an `area_detector` type (not built yet) |
| Plain analog values (`ai`, `calc`)? | work as they are with `type: readback` |

### Beamline / safety
| Question | Why |
|---|---|
| Shutter / interlock status PV? | show it; later refuse scans when closed |
| Monochromator / energy PV? Energy scans needed? | `energy_scan` plan is on the roadmap |
| Which scans do users actually need (count, 1-D, 2-D, energy, fly)? | what to build next |

## 2. When the names arrive

```bash
conda activate bluesky && cd /mnt/j/nsrrc-bluesky
cp config/beamline_template.yaml config/<beamline>.yaml     # fill it in

# quick look at one PV by hand
export EPICS_CA_ADDR_LIST="<address>" EPICS_CA_AUTO_ADDR_LIST=NO
caget <PV>  <RECORD>.RTYP

# check the whole file: connects? right type? writable? (no UI, nothing is moved)
python -m nsrrc_bluesky --config config/<beamline>.yaml --check

# then start the UI
python -m nsrrc_bluesky --config config/<beamline>.yaml
```

`--check` only reads PVs; it never writes or moves anything. It exits with code 1 if any
device has an error. Read the `->` lines under a device for what to change.

## 3. Beamline details and the repository

`config/<beamline>.yaml` (PV names, gateway address) is committed to the repository while
the project is under development. The repository is planned to become private; to do that
on GitHub: Settings → General → Danger Zone → Change visibility.

Never committed: user data (`data/` is in `.gitignore`), passwords or other
credentials. Tests keep using the simulator PVs (`TEST:*`) only, never beamline PVs.
