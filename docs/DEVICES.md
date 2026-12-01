# Device configuration reference (`config/*.yaml`)

```yaml
beamline: BL07A                 # stored in every start document and the window title
epics:
  ca_addr_list: "10.1.1.255"    # CA gateway / broadcast address(es), space separated
  ca_auto_addr_list: false      # usually false behind NAT / WSL2
data_dir: /data/bl07a/bluesky   # relative paths resolve against the repo root
connect_timeout: 5.0            # seconds per device at startup

devices:
  - name: theta                 # python/document key (unique, no spaces)
    label: Theta                # shown in the UI (default: name)
    type: motor                 # motor | setpoint | readback
    pv: BL07A:m1                # motor record prefix, or the PV
    step: 0.01                  # tweak step in the device panel
    units: deg                  # optional, display only (motor EGU is used if empty)
  - name: tempsp
    type: setpoint
    pv: BL07A:T:SP              # written
    readback_pv: BL07A:T:RBV    # optional separate readback
  - name: i0
    type: readback
    pv: BL07A:scaler1.S2
  - name: ring
    type: readback
    pv: SR:Current
    kind: monitor               # shown live but not offered as a scan detector
```

| `type`     | ophyd class                         | default `kind` | UI                                   |
|------------|-------------------------------------|----------------|--------------------------------------|
| `motor`    | `ophyd.EpicsMotor`                  | positioner     | readback, setpoint, Move, Stop, tweak |
| `setpoint` | `ophyd.EpicsSignal` (+write_pv)     | positioner     | same; Stop is a no-op                 |
| `readback` | `ophyd.EpicsSignalRO`               | detector       | live value; selectable as detector    |

`kind` may be overridden: `positioner`, `detector`, `monitor`.

## Behaviour
- Devices that fail to connect are shown as *disconnected* with the error in a
  "Connection problems" box; the rest of the UI works.
- Positioners are the choices for scan motors; detectors are the checkboxes.
- All `detectors` ticked are read at every point; motors are recorded automatically.

## Planned device types (see ROADMAP)
- `scaler` (SIS3820 / Joerger via `ophyd.scaler.ScalerCH`) with preset time.
- `area_detector` (ophyd `AreaDetector` + HDF5 plugin) — images written by the IOC, file
  references stored in the run.
- `mono` / energy pseudo-positioner for energy scans.
- ophyd-async devices (`ophyd_async.epics`) when flyscanning is needed.

## Simulator PVs (`config/sim_ioc.db`)
| PV             | Record | Meaning                                   |
|----------------|--------|-------------------------------------------|
| `TEST:m1`      | ao     | Sample X                                  |
| `TEST:m2`      | ao     | Sample Y                                  |
| `TEST:det`     | calc   | 2-D Gaussian of (m1, m2) + noise          |
| `TEST:det2`    | calc   | linear in m1 + noise                      |
| `TEST:counter` | calc   | heartbeat, increments every 0.5 s         |

Base `softIoc` has no motor record support; real motor records need a motor-module IOC.
