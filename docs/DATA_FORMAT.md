# Data format

Every run (one Bluesky `start`…`stop` pair) is written by `RunWriter` to

```
<data_dir>/<YYYY-MM-DD>/scan<scan_id:05d>_<uid[:8]>/
├── run.h5           HDF5, all streams
├── primary.csv      flat table of the primary stream (scalars only)
├── start.json       start document (plan, motors, detectors, sample, user, comment, versions)
├── stop.json        stop document (exit_status, num_events, reason)
└── documents.jsonl  every document in order: {"name": ..., "doc": ...}
```

`scan_id` is persistent across sessions (`<data_dir>/.re_metadata`). `uid` is globally unique.

## `run.h5`
```
/                     attrs: uid, scan_id, plan_name, start (JSON), stop (JSON)
/primary/<key>        one 1-D dataset per data key (N points); arrays become N×… datasets
/primary/time         event timestamps (epoch seconds)
/primary/seq_num      1-based point index
/primary/<key>.attrs  source (PV), units
/primary.attrs        config/<device>/<field> = configuration values from the descriptor
/<other stream>/…     e.g. "baseline" if added later
```

## `primary.csv`
Columns: `seq_num, time, <data keys…>`. Array-valued keys are omitted (use HDF5).

## Reading
```python
import pandas as pd, h5py, json, glob
run = sorted(glob.glob("data/*/scan*"))[-1]
df = pd.read_csv(f"{run}/primary.csv")
with h5py.File(f"{run}/run.h5") as h5:
    meta = json.loads(h5.attrs["start"])
    det = h5["primary/det"][...]
```
For machine learning, `documents.jsonl` is the lossless source: it can be replayed into
Bluesky callbacks (`bluesky.callbacks`) or loaded into databroker/tiled later.

## Notes
- Pausing then resuming may repeat the interrupted point (Bluesky rewinds to the last
  checkpoint); `seq_num` stays monotonic, so duplicates are visible as an extra row.
- Writing happens at `stop`; a crash mid-run loses the buffered events of that run
  (incremental writing is on the roadmap).
- Aborted runs are still written with `exit_status: "abort"` in `stop.json`.
