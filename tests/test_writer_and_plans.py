"""Headless tests that need no EPICS: plans + RunWriter with ophyd.sim devices."""
import h5py
import pandas as pd
from bluesky import RunEngine
from ophyd.sim import det, motor, motor2

from nsrrc_bluesky import plans
from nsrrc_bluesky.data.writer import RunWriter, list_runs


def test_scan_writes_h5_and_csv(tmp_path):
    RE = RunEngine({})
    writer = RunWriter(tmp_path)
    RE.subscribe(writer)
    (uid,) = RE(plans.scan_1d([det], motor, -1, 1, 5, md={"sample": "test"}))
    run_dir = writer.last_run_dir
    assert run_dir is not None and run_dir.exists()
    for f in ("run.h5", "primary.csv", "start.json", "stop.json", "documents.jsonl"):
        assert (run_dir / f).exists(), f
    df = pd.read_csv(run_dir / "primary.csv")
    assert list(df["motor"]) == [-1.0, -0.5, 0.0, 0.5, 1.0]
    with h5py.File(run_dir / "run.h5") as h5:
        assert h5.attrs["uid"] == uid
        assert h5["primary/det"].shape == (5,)
        assert h5["primary/motor"].shape == (5,)
    runs = list_runs(tmp_path)
    assert len(runs) == 1 and runs[0]["sample"] == "test"


def test_grid_and_count(tmp_path):
    RE = RunEngine({})
    writer = RunWriter(tmp_path)
    RE.subscribe(writer)
    RE(plans.grid_2d([det], motor, -1, 1, 3, motor2, -1, 1, 2))
    with h5py.File(writer.last_run_dir / "run.h5") as h5:
        assert h5["primary/det"].shape == (6,)
    RE(plans.count_plan([det], num=4))
    df = pd.read_csv(writer.last_run_dir / "primary.csv")
    assert len(df) == 4
