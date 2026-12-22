# Project status — 2026-12-22 (v0.2.0)

## Short report

Version 0.2.0 moves the project from "simulator only" to "first real beamline". The
beamline is **TPS 44A**. Its full EPICS record list (30,645 names, a `dbl` dump) is now in the
repository, and every PV family in it has been identified from its name. Based on that,
pseudo-code for the 44A devices and measurement plans has been written. There is a first
`config/44a.yaml` with 29 devices, and all its PV names are in the record list. A read-only
`--check` command verifies a config against the live PVs.

The 44A PVs can't be reached from the development PC (WSL2, not on the beamline network).
A `--check` run there reported 0 of 29 devices connected, as expected. **Live verification is
the next step**, on the Ubuntu machine on the 44A network. Until then, all ~/? marks in
`docs/44A_PV_MAP.md` are educated guesses.

## Where things stand

| Area | Status |
|---|---|
| Core UI (device panel, scans, live plot/table, run browser, HDF5/CSV/JSON writer) | ✅ done, tested on the simulator (v0.1.x) |
| `--check` (PV connect, record type, units, write access) | ✅ done (v0.2.0); slow when PVs are unreachable, see "Known issues" |
| 44A record list | ✅ `config/pvlists/44a-dbl-all.txt` |
| 44A PV interpretation + planned subroutines | ✅ `docs/44A_PV_MAP.md` (from names only, not yet verified) |
| 44A config | 🟡 draft `config/44a.yaml`: sample stages, mono, Slits1, KB pitch, Counter01, blade currents, monitors |
| Live test at 44A | ⏳ waiting: run `--check` on the Ubuntu beamline machine |
| Counter (scaler-like) device with preset time | ⏳ next; the counter channels in `44a.yaml` are read but don't start a count yet |
| Energy scan, slit/mirror alignment, camera, temperature plans | ⏳ planned (pseudo-code in `docs/44A_PV_MAP.md` §2) |

Tests: `python -m pytest tests -q`: 6 passed (run inside an activated `bluesky` env, so that
`softIoc` is on PATH; otherwise the EPICS tests are skipped).

## Known issues
- `--check` connects to PVs one at a time, waiting `connect_timeout` for each (3 tries per motor).
  With nothing reachable, the 29-device `44a.yaml` took 4 min 36 s. Fix: connect all PVs at once.
- Counter channels (`44a:Counter01:RDAL:CH*`) are only read, not triggered, so the values may be stale.

## Next steps
1. On the 44A Ubuntu machine: `git pull`, then `caget 44a:QMono:Energy.RTYP`, then
   `python -m nsrrc_bluesky --config config/44a.yaml --check`. Send back the report.
2. Ask the beamline staff the questions in `docs/44A_PV_MAP.md` §3 (counter channel map,
   which axes may be moved, energy units, injection gating).
3. Implement the `Counter` device and `count_counter`, then `energy_scan`.
4. Make `--check` connect in parallel.
