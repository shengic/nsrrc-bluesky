"""Plan factories used by the UI. Each returns a Bluesky plan (generator)."""
from __future__ import annotations

from bluesky import plans as bp


def count_plan(detectors, num: int = 1, delay: float = 0.0, md: dict | None = None):
    return bp.count(detectors, num=num, delay=delay, md=md or {})


def scan_1d(detectors, motor, start: float, stop: float, num: int, relative: bool = False, md: dict | None = None):
    plan = bp.rel_scan if relative else bp.scan
    return plan(detectors, motor, start, stop, num, md=md or {})


def grid_2d(detectors, slow, s0, s1, sn, fast, f0, f1, fn, snake: bool = True, relative: bool = False, md: dict | None = None):
    plan = bp.rel_grid_scan if relative else bp.grid_scan
    return plan(detectors, slow, s0, s1, sn, fast, f0, f1, fn, snake_axes=snake, md=md or {})
