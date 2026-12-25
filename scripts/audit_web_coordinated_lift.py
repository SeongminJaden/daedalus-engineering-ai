"""Compare simultaneous pin lift occupancy against the synthetic workcell source."""
import argparse
import json
import math
from pathlib import Path

from scripts.audit_web_pin_timing import compare
from scripts.prepare_complex_workcell_motion import TRACKS


def checked(intervals):
    if intervals is None:
        return None
    out = []
    for lo, hi in intervals:
        if not (math.isfinite(lo) and math.isfinite(hi) and 0 <= lo < hi <= 1):
            raise ValueError("Expected finite intervals inside the clip")
        if out and lo < out[-1][1]:
            raise ValueError("Intervals must be ordered and disjoint")
        out.append([lo, hi])
    return out


def intersection(a, b):
    a, b = checked(a), checked(b)
    if a is None or b is None:
        return None
    return [[max(x[0], y[0]), min(x[1], y[1])] for x in a for y in b
            if max(x[0], y[0]) < min(x[1], y[1])]


def duration(intervals):
    return sum(hi-lo for lo, hi in intervals)


def occupancy(events):
    return intersection(*(events["intervals_s"][name] for name in TRACKS))


def summarize(timing):
    source, supplied = (occupancy(timing[name]) for name in ("source", "supplied"))
    result = dict(source_intervals_s=source, supplied_intervals_s=supplied)
    if source is None or supplied is None:
        return dict(result, comparison="unavailable")
    common = duration(intersection(source, supplied))
    truth, predicted = duration(source), duration(supplied)
    return dict(result, true_positive_s=common, missed_s=max(0., truth-common),
                spurious_s=max(0., predicted-common),
                precision=common/predicted if predicted else None,
                recall=common/truth if truth else None)


def audit(candidate, threshold_mm=15.):
    timing = compare(candidate, threshold_mm)
    return dict(schema="daedalus.web_coordinated_lift.v1",
                source_sha256=timing["source_sha256"], supplied_sha256=timing["supplied_sha256"],
                threshold_mm=threshold_mm, **summarize(timing),
                scope="Simultaneous root lift above an illustrative threshold in a synthetic clip. "
                      "Occupancy does not establish contact, collision or safety.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate", type=Path)
    parser.add_argument("--threshold-mm", type=float, default=15.)
    args = parser.parse_args()
    print(json.dumps(audit(args.candidate.read_bytes(), args.threshold_mm), indent=2, allow_nan=False))
