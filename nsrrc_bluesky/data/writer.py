"""Save every Bluesky run to disk as HDF5 + CSV + raw documents.

Layout (one directory per run):
    <data_dir>/<YYYY-MM-DD>/scan<scan_id:05d>_<uid8>/
        run.h5            all streams as datasets, start/stop docs as JSON attrs
        primary.csv       the primary stream as a flat table (scalars only)
        start.json / stop.json
        documents.jsonl   every document, in order (full provenance / replay)
"""
from __future__ import annotations

import datetime as _dt
import json
import logging
from collections import defaultdict
from pathlib import Path

import h5py
import numpy as np
import pandas as pd
from bluesky.callbacks import CallbackBase

log = logging.getLogger(__name__)


def _json_default(obj):
    if isinstance(obj, (np.generic,)):
        return obj.item()
    if isinstance(obj, np.ndarray):
        return obj.tolist()
    if isinstance(obj, Path):
        return str(obj)
    return str(obj)


class RunWriter(CallbackBase):
    """Bluesky callback that writes a run when its stop document arrives."""

    def __init__(self, data_dir: str | Path):
        self.data_dir = Path(data_dir)
        self._reset()
        self.last_run_dir: Path | None = None

    def _reset(self):
        self._start = None
        self._descriptors: dict[str, dict] = {}
        self._events: dict[str, list] = defaultdict(list)  # stream name -> events
        self._docs: list[tuple[str, dict]] = []

    # ---- document handlers -------------------------------------------------
    def __call__(self, name, doc):
        self._docs.append((name, doc))
        return super().__call__(name, doc)

    def start(self, doc):
        self._reset()
        self._docs.append(("start", doc))
        self._start = doc

    def descriptor(self, doc):
        self._descriptors[doc["uid"]] = doc

    def event(self, doc):
        stream = self._descriptors[doc["descriptor"]].get("name", "primary")
        self._events[stream].append(doc)

    def stop(self, doc):
        if self._start is None:
            return
        try:
            self.last_run_dir = self._write(doc)
            log.info("run saved to %s", self.last_run_dir)
        except Exception:
            log.exception("failed to write run %s", self._start.get("uid"))
        finally:
            self._reset()

    # ---- writing -----------------------------------------------------------
    def run_dir_for(self, start_doc) -> Path:
        day = _dt.datetime.fromtimestamp(start_doc["time"]).strftime("%Y-%m-%d")
        scan_id = int(start_doc.get("scan_id", 0))
        return self.data_dir / day / f"scan{scan_id:05d}_{start_doc['uid'][:8]}"

    def _write(self, stop_doc) -> Path:
        start = self._start
        run_dir = self.run_dir_for(start)
        run_dir.mkdir(parents=True, exist_ok=True)

        (run_dir / "start.json").write_text(json.dumps(start, indent=2, default=_json_default))
        (run_dir / "stop.json").write_text(json.dumps(stop_doc, indent=2, default=_json_default))
        with open(run_dir / "documents.jsonl", "w") as fh:
            for name, doc in self._docs:
                fh.write(json.dumps({"name": name, "doc": doc}, default=_json_default) + "\n")

        with h5py.File(run_dir / "run.h5", "w") as h5:
            h5.attrs["start"] = json.dumps(start, default=_json_default)
            h5.attrs["stop"] = json.dumps(stop_doc, default=_json_default)
            h5.attrs["uid"] = start["uid"]
            h5.attrs["scan_id"] = int(start.get("scan_id", 0))
            h5.attrs["plan_name"] = str(start.get("plan_name", ""))
            for stream, events in self._events.items():
                grp = h5.create_group(stream)
                table = self._stream_table(stream, events)
                for key, values in table.items():
                    arr = np.asarray(values)
                    if arr.dtype.kind in "OU":
                        arr = arr.astype(h5py.string_dtype())
                    grp.create_dataset(key, data=arr)
                grp.create_dataset("time", data=np.asarray([e["time"] for e in events]))
                grp.create_dataset("seq_num", data=np.asarray([e["seq_num"] for e in events]))
                desc = next(d for d in self._descriptors.values() if d.get("name") == stream)
                for key, meta in desc.get("data_keys", {}).items():
                    if key in grp:
                        grp[key].attrs["source"] = str(meta.get("source", ""))
                        grp[key].attrs["units"] = str(meta.get("units") or "")
                # configuration (e.g. motor settings) stored as attrs
                for obj, conf in desc.get("configuration", {}).items():
                    for ck, cv in conf.get("data", {}).items():
                        try:
                            grp.attrs[f"config/{obj}/{ck}"] = cv
                        except TypeError:
                            grp.attrs[f"config/{obj}/{ck}"] = json.dumps(cv, default=_json_default)

        primary = self._events.get("primary")
        if primary:
            df = self.primary_dataframe(primary)
            df.to_csv(run_dir / "primary.csv", index=False)
        return run_dir

    @staticmethod
    def _stream_table(stream, events) -> dict[str, list]:
        keys = sorted({k for e in events for k in e["data"]})
        table = {k: [e["data"].get(k, np.nan) for e in events] for k in keys}
        return table

    @staticmethod
    def primary_dataframe(events) -> pd.DataFrame:
        rows = []
        for e in events:
            row = {"seq_num": e["seq_num"], "time": e["time"]}
            for k, v in e["data"].items():
                if np.ndim(v) == 0:
                    row[k] = v
            rows.append(row)
        return pd.DataFrame(rows)


def list_runs(data_dir: str | Path) -> list[dict]:
    """Return start documents (+ path) of all saved runs, newest first."""
    runs = []
    for start_file in Path(data_dir).glob("*/*/start.json"):
        try:
            doc = json.loads(start_file.read_text())
        except Exception:  # noqa: BLE001
            continue
        doc["_path"] = str(start_file.parent)
        runs.append(doc)
    runs.sort(key=lambda d: d.get("time", 0), reverse=True)
    return runs
