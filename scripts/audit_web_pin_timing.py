"""Measure the order and overlap of synthetic workcell pin lift events."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

from scripts.audit_complex_workcell_motion_return import tracks
from scripts.prepare_complex_workcell_motion import TRACKS, build


def lift_intervals(track, threshold_m):
    if not np.isfinite(threshold_m) or threshold_m <= 0:
        raise ValueError("Expected positive finite lift threshold")
    if track is None:
        return None
    _, keys, xyz = track
    times = sorted({0., 1., *(float(t) for t in keys if 0 < t < 1)})
    heights = np.interp(times, keys, xyz[:, 1])
    heights = heights - heights[0]
    intervals = []
    for a, b, ha, hb in zip(times, times[1:], heights, heights[1:]):
        if ha < threshold_m and hb < threshold_m:
            continue
        if ha >= threshold_m and hb >= threshold_m:
            lo, hi = a, b
        else:
            crossing = a + (b-a)*(threshold_m-ha)/(hb-ha)
            lo, hi = (a, crossing) if ha >= threshold_m else (crossing, b)
        if hi <= lo:
            continue
        if intervals and abs(intervals[-1][1]-lo) < 1e-12:
            intervals[-1][1] = hi
        else:
            intervals.append([lo, hi])
    return intervals


def events(blob, threshold_m):
    motion = tracks(blob)
    intervals = {name: lift_intervals(motion[name], threshold_m) for name in TRACKS}
    first, second = intervals.values()
    lag = overlap = None
    if first is not None and second is not None:
        if first and second:
            lag = second[0][0] - first[0][0]
        overlap = sum(max(0., min(a[1], b[1])-max(a[0], b[0]))
                      for a in first for b in second)
    return dict(intervals_s=intervals, second_minus_first_start_s=lag, overlap_s=overlap)


def compare(candidate, threshold_mm=15.):
    if not np.isfinite(threshold_mm) or threshold_mm <= 0:
        raise ValueError("Expected positive finite lift threshold")
    source, _ = build()
    return dict(schema="daedalus.web_pin_timing.v1",
                source_sha256=hashlib.sha256(source).hexdigest(),
                supplied_sha256=hashlib.sha256(candidate).hexdigest(),
                threshold_mm=threshold_mm,
                source=events(source, threshold_mm/1000),
                supplied=events(candidate, threshold_mm/1000),
                scope="Linear root Y displacement relative to clip start, over 0–1 s. "
                      "Lift threshold is illustrative and does not establish contact or safety.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate", type=Path)
    parser.add_argument("--threshold-mm", type=float, default=15.)
    args = parser.parse_args()
    print(json.dumps(compare(args.candidate.read_bytes(), args.threshold_mm), indent=2, allow_nan=False))
