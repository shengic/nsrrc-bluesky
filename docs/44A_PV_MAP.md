# Beamline 44A — PV map and planned subroutines

Source: `config/pvlists/44a-dbl-all.txt` (`dbl` dump, 30,645 record names, no record types).
Everything below is **inferred from names only**. Each row has a confidence mark:
**✔** = standard EPICS module, the names are unambiguous; **~** = likely; **?** = guess.
Before writing code against a row, confirm it with `python -m nsrrc_bluesky --check`
(which reads `.RTYP`), and confirm with the beamline staff which rows users actually need.

Naming: `44a:` = motion / detector IOC records; `44a-<Section>:` = per-section
infrastructure (vacuum, water, temperature, cameras, power).

---

## 1. What the PVs are

### 1.1 Motion — Galil DMC controllers (✔ Galil `motor` module, GalilSup)

| Pattern | Count | Meaning |
|---|---|---|
| `44a:DMC-NN:A`…`H` | 94 axes on 16 controllers | Raw Galil axis motor records |
| `44a:DMC-NN:<axis>_*_SP / _MON / _STATUS / _CMD` | ~18k | Galil driver internals (brake, encoder, SSI, stall, limits config). **Not for the UI**. |
| `44a:DMC-NN:Prof1:*` | | Galil trajectory profile (PVT fly scans) ✔ |
| `44a:DMC-NN:S_*`, `T_*`, `I..P_*TRANSFORM_SP` | | Galil coordinate systems and kinematic transforms |
| `44a:DMC-NN:GalilAi#/Ao#/Bi#/Bo#` | | Controller analog/digital I/O |
| `44a:alldone`, `44a:moving`, `44a:allstop` | 1 each | Beamline-wide "all motors done", "anything moving", **STOP ALL** ~ |

**Named axes**: 94 names that match the 94 DMC axes, for example `44a:CM:Bender`, `44a:SMP:X`.
Each has its own `_VELO_SP`, `_MRES_SP`, `_STOPGO_CMD`, … and **these are the names to
use**. ~Each is the user-facing motor record. Per-axis helpers:

| Suffix | Meaning |
|---|---|
| `<axis>` | motor record (`.VAL`, `.RBV`, `.DMOV`, `.STOP`, `.HLM/.LLM`) ~ |
| `<axis>GoHome`, `<axis>Homed` | start homing; "has been homed" flag ~ |
| `<axis>Limit`, `<axis>Limit-<other>` | software limit / collision limit against a neighbour axis ~ |
| `<axis>_able`, `<axis>_ableput` | enable/disable the axis (motor record `.CNEN`-like) ~ |
| `<axis>mot_onoff`, `mot_timer*`, `mot_settime` | auto motor-power-off after idle time ? |
| `<axis>_PREM_CMD` / `_POST_CMD` | commands run before/after a move (Galil PREM/POST) ✔ |

### 1.2 Optics and stages (named axes)

| Group | Real axes | Pseudo axes (calc) | Likely device | Conf. |
|---|---|---|---|---|
| `44a:Mask` | X Z | – | white-beam mask; `44a-Mask:Lock-X/Z:Unlock*` = mechanical lock with timeout | ~ |
| `44a:Slits1–3` | XPlus XMinus ZPlus ZMinus | XCenter XOpening ZCenter ZOpening | 4-blade slits; `44a:SLIT_#H/V:Drive/Readback/Done/Stop` = soft-motor interface | ✔ |
| `44a-Slits1–3:CurMD:FI1–4`, `FI` | – | – | **blade photocurrents** (4 blades + total) from a current monitor, `Range` selectable → beam position / centring | ~ |
| `44a:CM` | Bender X1 X2 Z1 Z2 Z3 | Pitch Roll Yaw X Z ZA | collimating mirror on a 3-Z/2-X hexapod-like support; `C1–C5`, `DVAL` = transform coefficients/drive | ~ |
| `44a:CM:Pos1–4:*` | – | – | **4 saved optics positions** (Save / Set / Move / Use per DOF) | ✔ |
| `44a:QMono` | Bragg Roll Z | **Energy** | monochromator; `QMono_NRG:Drive/Readback/Done/Stop/Sync` = energy soft motor; `BraggOffset`, `BraggCalibrate`, `BraggCaliEnergy` = energy calibration; `Bragg:Encoder*`, `Adj*` = encoder correction | ✔/~ |
| `44a:HHRM` | X1 Z1 Z2 Z3 | Pitch Roll X Z ZA | harmonic-rejection mirror | ~ |
| `44a:TFM` | BenderL BenderR X1 X2 Z1 Z2 Z3 | Pitch Roll Yaw X Z ZA | toroidal focusing mirror, with `Pos1–4` presets | ~ |
| `44a:OT` | Z1 Z2 Z3 | Pitch Roll Z ZA | optical table | ~ |
| `44a:JJSlits1–4` | (blades) | XCenter XOpening ZCenter ZOpening | JJ X-ray slits (the centre/gap axes are the motors here) | ✔ |
| `44a:KB4WS` | XPlus XMinus ZPlus ZMinus Z | Center/Opening | slit before the KB mirrors | ~ |
| `44a:HFM`, `44a:VFM` | Pitch X Z | – | KB horizontal / vertical focusing mirrors | ✔ |
| `44a:SMP` | R X Z | – | **sample stage 1** (rotation + XZ) | ~ |
| `44a:SMP2` | X Z | – | sample stage 2 | ~ |
| `44a:HTRS`, `44a:HTR` | R X Z / X Z | – | heater stage (sample heating) | ? |
| `44a:Cryo` | X Z | – | cryostat position | ~ |
| `44a:MSStage` | X Y Z | – | stage for "MS" (microscope? mass spectrometer?) | ? |
| `44a:MaiaStage` | X Z | – | Maia detector stage | ✔ |
| `44a:OM1`, `OM2` | X Y Z | – | optical microscopes | ~ |
| `44a:GIC1–6` | Z | – | 6 gas ionization chambers, each insertable in Z | ? |
| `44a:REF` | R | – | reference foil wheel (energy calibration) | ? |
| `44a:<grp>:SyncPM` | – | – | re-sync pseudo axes with real-axis readbacks | ~ |

### 1.3 Motion sequencer (IOC side)

`44a:MotorTimer:SMP:` and `44a:MotorTimer:SMP2:` contain a **30-entry position list**
(`<n>:X`, `<n>:Z`, `<n>:R`, `<n>:Delay`, `<n>:Use`, `<n>:Load`) with `Start` and `Stop` controls.
The IOC moves the sample through these positions, dwelling at each one. ~ (an IOC-side
"visit list" that runs without the PC).

### 1.4 Detectors

| Pattern | Meaning | Conf. |
|---|---|---|
| `44a:Counter01`, `Counter02` | 8-channel counters (scaler-like). `TPR`/`TPRF` = time preset, `CPR` = count preset, `STRT`/`STOP`, `MOD`, `MOD:CNTR_STA` = run state, `TMR` = elapsed time, `RDAL:CH0–7` = channel counts, `RDAL:CHT` = total, `CLAL` = clear, `AutoRestart*` = continuous mode | ~ |
| `44a:CA5351-00 … -08` | 9 **current amplifiers** (in front of the ion chambers/diodes that feed the counters): `Gain`, `RiseTime`, `Filter`, `Suppression*` (offset current), `ZeroCheck`, `Overload:rb`, `Intensity`; `Cmd`/`Rsp` = serial | ~ |
| `44a-Scr1–5:AD:*` | 5 **areaDetector cameras** viewing beam screens: `cam1` (Acquire, AcquireTime, ImageMode), `Stats1/2` (CentroidX/Y, SigmaX/Y, Total, MaxValue), `ROI1`, `Proc1`, `Trans1/2`, `image1` | ✔ |
| `44a-Scr1–5:PspPlt:Pos-SP / Pos-RB` | phosphor screen plate in/out (pneumatic) | ~ |
| `44a-Maia:*` | Maia detector section (only vacuum here; the detector itself is on another IOC) | ✔ |

### 1.5 Sample environment

| Pattern | Meaning | Conf. |
|---|---|---|
| `44a:Cryostation:*` | closed-cycle cryostat (looks like Montana Instruments): `SampleTemp`, `PlatformTemp`, `Temp` (setpoint) / `Temprb`, `SampleStability`, `CoolDown`, `WarmUp`, `StandBy`, `Stop`, `ChamberPressure` | ~ |
| `44a-e3k:TempC-1:*` | temperature controller (Eurotherm-3000-like): `SP`, `PV:RBV`, `RR` (ramp rate), PID `P/I/D`, `MAN`, `O`, `Tol`, `Done:RBV`; `seg1–9:*` = 9-segment ramp/dwell program | ~ |
| `44a-ISEG00–07:CH0–1:*` | 16 iseg HV channels: `Vset/Vrb/Vout`, `Iset/Irb/Iout`, `HVON`, `Kill`, `Polarity`, `Slow*` = slow voltage ramp, for detector or ion-chamber bias | ✔ |
| `44a-<Sec>:TSn-<X>:Temp-I / Setpoint-SP / Setpoint-RB / Alarm-I` | regulated heaters on CM, HHRM and TFM (bender and crystal temperature control) | ~ |

### 1.6 Infrastructure (watch only, never moved by scans)

| Pattern | Meaning |
|---|---|
| `44a-<Sec>:Vac-IG-N:Pres-I`, `:Pressure`, `:Status` | ion/cold-cathode gauge pressure ✔ |
| `44a-<Sec>:Vac-IP-NN:PRES/CUR/VOLT/STAT` | ion pump ✔ |
| `44a-<Sec>:HHL-TSn-<x>:Temp-I` | component temperature (thermocouple) ✔ |
| `44a-<Sec>:HHL-WCC-<x>:Flow-I / Temp-I` | cooling water flow / temperature ✔ |
| `…-SEVR`, `…-AL1–4`, `…-Acal` | alarm severity / alarm limits for the above |
| `44a-SPM01–03:*` | electrical power meters (V, I, kW, THD, sag/swell alarms): facility only |
| `TPSBL:InjLongGateOn` | TPS **injection gate** (top-up injection is in progress) ✔ |
| `44a:HEARTBEAT`, `CPU_CNT`, `UPTIME`, `IOC_CPU_LOAD`, … | iocStats ✔ |
| `44a:SR_*` | autosave status ✔ |

? Probable section order along the beam (guessed from the vacuum numbering IG-1…IG-9): BeW1 (Be window) → PSt1 → Mask → Slits1 → CM → PSt2 → QMono →
Slits2 → HHRM → TFM → PSt3 → Slits3 → Scr1–5 (spread along the beamline) → KB/sample → Maia.
(~ PSt = photon-shutter section; the shutter itself is not in this dump.)

---

## 2. Planned subroutines (pseudo-code)

The layers follow the existing structure: **device classes** in `devices.py` (new `type:` values),
then **plans** in `plans.py`, then a **page** in `ui/scan_panel.py`. Names marked `NEW_TYPE` would
need an entry in `config.VALID_TYPES` (see CLAUDE.md → Conventions).

### 2.1 Device layer

```text
# A. existing type: motor   -> ophyd EpicsMotor
#    all named axes AND (after RTYP check) the pseudo axes CM:Pitch, QMono:Energy, Slits1:XOpening …
device sample_x   : motor  pv=44a:SMP:X
device energy     : motor  pv=44a:QMono:Energy        # if RTYP==motor; else NEW_TYPE soft_motor below

# B. NEW_TYPE soft_motor   -> Drive/Readback/Done/Stop interface
class SoftMotor(prefix):            # e.g. 44a:QMono_NRG, 44a:CM_PITCH, 44a:SLIT_1H
    setpoint = prefix:Drive
    readback = prefix:Readback
    done     = prefix:Done          # 1 = finished
    stop()   -> put prefix:Stop 1
    set(v)   -> put Drive v; wait until Done==1 (timeout); return status

# C. NEW_TYPE slit   -> composite, one device for a slit set
class Slit(prefix):                 # 44a:Slits1, 44a:JJSlits2, 44a:KB4WS
    xc, xg, zc, zg = motors prefix:XCenter, XOpening, ZCenter, ZOpening
    blades         = prefix:XPlus/XMinus/ZPlus/ZMinus (read-only in UI)
    blade_current  = optional 44a-SlitsN:CurMD:FI1..4  (detector components)

# D. NEW_TYPE counter   -> trigger/read like a scaler
class Counter(prefix):              # 44a:Counter01
    preset_time = prefix:TPR
    start       = prefix:STRT
    stop        = prefix:STOP
    clear       = prefix:CLAL
    state       = prefix:MOD:CNTR_STA     # ? need value meanings
    channels    = prefix:RDAL:CH0..CH7    # names from config: {ch0: I0, ch1: It, ch2: Iref, ...}
    trigger():  clear -> put preset_time -> put start -> wait state==idle (or TMR>=TPR) -> status done
    read():     {name_chN: RDAL:CHN for configured channels}, plus elapsed time TMR

# E. NEW_TYPE current_amp  (configuration only, recorded in the start document)
class CurrentAmp(prefix):           # 44a:CA5351-00
    gain       = prefix:Gain / Gain:rb
    rise_time  = prefix:RiseTime / RiseTime:rb
    suppression= prefix:Suppression / Suppression:rb
    overload   = prefix:Overload:rb        # watch: flag the point if overloaded
    read_configuration() -> {gain, rise_time, suppression}

# F. NEW_TYPE camera   -> areaDetector, stats only (no image saving in v1)
class ScreenCamera(prefix):         # 44a-Scr3
    screen      = prefix:PspPlt:Pos-SP / Pos-RB    # in/out
    acquire     = prefix:AD:cam1:Acquire, AcquireTime, ImageMode=Single
    stats       = prefix:AD:Stats1:{CentroidX,CentroidY,SigmaX,SigmaY,Total,MaxValue}_RBV
    trigger():  put Acquire 1 -> wait Acquire_RBV==0 -> status done
    read():     stats values

# G. NEW_TYPE temperature   -> setpoint with "stable" wait
class TempController(sp, rbv, done_or_tol):   # e3k:TempC-1, Cryostation
    set(T): put SP=T; wait |rbv-T| < tol for settle_time  (Cryostation: SampleStability < x)

# H. monitors (existing type: readback, kind: monitor)
#    ring/beam: TPSBL:InjLongGateOn; vacuum Vac-IG-*:Pres-I; water HHL-WCC-*:Flow-I
```

### 2.2 Safety and status subroutines

```text
def beamline_ready() -> (ok, reasons):          # run before every plan; also a UI status light
    for gauge in watched Vac-IG pressures:  reason if pressure > limit or SEVR == MAJOR
    for flow  in watched HHL-WCC flows:     reason if SEVR == MAJOR
    reason if 44a:HEARTBEAT not updating          # IOC dead
    reason if any scan motor not Homed (<axis>Homed == 0)
    reason if 44a:moving == 1 and no plan is running
    return (no reasons, reasons)

def stop_all():                                  # big red button
    put 44a:allstop 1;  RE.request_pause() / abort

suspenders (bluesky.suspenders):
    SuspendBoolHigh(TPSBL:InjLongGateOn)  -> optional: pause counting during injection, resume after
    SuspendFloor/Ceil on a key vacuum gauge -> pause when vacuum is bad
    SuspendBoolHigh(CA5351-xx:Overload:rb)  -> or just mark the point
```

### 2.3 Measurement plans

```text
def count_counter(counter, time, num):                 # extends existing count_plan
    configure counter.preset_time = time
    record current_amp config in md
    yield from count([counter], num)

def energy_scan(energy, counter, regions, md):         # XAS-style; regions in eV relative to E0
    # regions = [(E0-200, E0-30, 5 eV, 1 s), (E0-30, E0+50, 0.3 eV, 2 s), (E0+50, E0+600, k-step, 3 s)]
    points = build_energy_list(regions)            # per-point count time
    check energy limits (QMono:Bragg limits)
    for E, t in points:
        move energy -> E   (wait Done)
        counter.preset_time = t
        trigger_and_read([counter, energy])
    derived columns in the UI: mu = ln(I0/It), ref = ln(It/Iref)

def energy_calibrate(ref_foil_E0):                     # uses REF wheel
    move 44a:REF:R to foil position
    energy_scan around E0 -> find edge (max derivative)
    offer: put QMono:BraggCaliEnergy = E0; press BraggCalibrate  (confirm with user, writes offset)

def slit_scan(slit, axis="XCenter", width, start, stop, num, counter):   # beam profile
    set slit opening on that axis to `width`
    scan_1d([counter], slit.axis, start, stop, num, relative=True)
    UI: derivative / peak, centre, FWHM

def knife_edge(blade_motor, counter, start, stop, num) # one blade, derivative gives the profile

def blade_centering(slit):                             # from CurMD blade currents, no scan needed
    read FI1..4; dx = (FI_R - FI_L)/(sum); dz = (FI_T - FI_B)/(sum)
    report offset; optional: move slit centre by -gain*dx

def mirror_pitch_optimize(pitch_motor, counter, rng, num):   # CM / TFM / HFM / VFM
    rel_scan pitch over ±rng
    find max of counter channel -> move to max (ask before moving)

def beam_on_screen(camera):                            # beam position check
    insert screen (Pos-SP=IN, wait Pos-RB)
    acquire N frames, average Stats centroid / sigma
    retract screen (always, also on error/abort -> finalize_wrapper)

def sample_map(x, z, counter_or_detector, ...):        # existing grid_2d over SMP:X / SMP:Z
    with optional snake; with optional per-point dwell

def position_list(stage, points, dwell, detectors):    # mirrors MotorTimer list, but PC-side
    for (x, z, r) in points: move all -> trigger_and_read
    (alternative: upload to 44a:MotorTimer:SMP:<n>:X/Z/R/Delay/Use, press Start, poll — IOC-run)

def temperature_series(tc, temps, settle, inner_plan): # Cryostation / e3k
    for T in temps:
        tc.set(T); wait stable for `settle`
        yield from inner_plan()        # e.g. energy_scan
        record T readback in every event

def hv_ramp(iseg_ch, V, rate):                         # detector bias; ramp, never jump
    check HVON; put SlowVset / use Slow* ramp; wait Vrb ≈ V

def optics_preset(mirror, n):                          # CM / TFM Pos1..4
    show Pos<n>:Desc and the stored Pos values; confirm; put Pos<n>:Set (or per-DOF Move)
```

### 2.4 Suggested order of implementation

1. **Config + check**: write `config/44a.yaml` with a few axes (SMP X/Z, QMono Energy, Slits1),
   Counter01 channels and watch PVs; run `--check` to get record types (this settles all ~ rows).
2. `Counter` device (D) and `count_counter`: the first real measurement.
3. `energy_scan` with Energy as a motor or soft motor (A/B).
4. `beamline_ready` and the injection/vacuum suspenders.
5. `Slit` device and `slit_scan` / `blade_centering`.
6. `ScreenCamera` and `beam_on_screen`.
7. Temperature series, HV ramp, presets, position list.

## 3. Questions for the beamline staff

1. Which named axes do users scan or move? Which may **never** be moved from this UI
   (mirror benders, mask, CM/TFM supports)?
2. Counter01/02 channel map: which channel is I0, It, Iref, fluorescence? What do the
   `MOD:CNTR_STA` values mean, and is the counter preset in seconds?
3. Is `QMono:Energy` a motor record (units eV or keV)? How is energy calibrated in practice?
4. Which CA5351 feeds which counter channel? Should the UI set gains or only record them?
5. Should counting pause during top-up injection (`TPSBL:InjLongGateOn`)?
6. What are the `GIC1–6`, `MSStage`, `HTR`/`HTRS` and `REF` stages actually for?
7. The CA gateway address and whether writes are allowed from the control PC.
