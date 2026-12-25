"""Refine uncertain separation intervals for two moving rigid workcell pins."""
import argparse
import json
import math
from pathlib import Path

import numpy as np

from scripts.adaptive_web_clearance_intervals import classify_interval
from scripts.audit_complex_workcell_motion_return import tracks
from scripts.audit_web_visibility_return import at_time, geometry
from scripts.bound_web_pin_pair_sweep import surface_gap
from scripts.bound_web_screen_sweep import sample_times
from scripts.compare_web_pin_pair_sweep import digest, rigid_pins
from scripts.prepare_complex_workcell_motion import TRACKS, build

MAX_SAMPLES = 65


def audit(blob, threshold_mm=10., max_depth=3):
    if (type(max_depth) is not int or not 0 <= max_depth <= 4
            or type(threshold_mm) not in (int, float) or not math.isfinite(threshold_mm)
            or threshold_mm <= 0):
        raise ValueError("Expected positive threshold and depth 0–4")
    source, _ = build()
    report = dict(schema="daedalus.web_adaptive_pin_pair.v1", source_sha256=digest(source),
                  supplied_sha256=digest(blob), threshold_mm=threshold_mm, max_depth=max_depth,
                  scope="Surface separation of two rigid translating pins only. Bounds exclude "
                        "solid containment, other bodies and physical contact.")
    try:
        rigid_pins(blob)
        motion = tracks(blob)
        if any(motion[n] is None for n in TRACKS):
            raise ValueError("Unresolved pin transforms")
        keys = sample_times(motion, 1)
        if keys is None:
            raise ValueError("Keyframe budget exceeded")
        scene = geometry(blob)
        names = tuple(TRACKS)
        samples, intervals = {}, []

        def gap(t):
            if t not in samples:
                if len(samples) >= MAX_SAMPLES:
                    raise ValueError("Sample budget exceeded")
                _, pins = at_time(scene, t)
                samples[t] = surface_gap(pins[names[0]][1], pins[names[1]][1])*1000
            return samples[t]

        def relative(t):
            positions = []
            for n in names:
                _, times, xyz = motion[n]
                positions.append(np.array([np.interp(t, times, xyz[:, i]) for i in range(3)]))
            return positions[0]-positions[1]

        def visit(a, b, depth):
            lo, hi = gap(a), gap(b)
            travel = float(np.linalg.norm(relative(b)-relative(a))*1000)
            lower, upper, state = classify_interval(lo, hi, travel, threshold_mm)
            if state == "unresolved" and depth < max_depth:
                mid = (a+b)/2
                visit(a, mid, depth+1)
                visit(mid, b, depth+1)
            else:
                intervals.append(dict(start_s=a, end_s=b, lower_mm=lower, upper_mm=upper, state=state))

        for a, b in zip(keys, keys[1:]):
            visit(a, b, 0)
        durations = {s: sum(r["end_s"]-r["start_s"] for r in intervals if r["state"] == s)
                     for s in ("above", "at_or_below", "unresolved")}
        return dict(report, status="measured", evaluations=len(samples), intervals=intervals,
                    duration_s=durations, min_sample_gap_mm=min(samples.values()))
    except (ValueError, KeyError, IndexError, TypeError) as exc:
        return dict(report, status="unresolved", reason=str(exc))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("candidate", nargs="?", type=Path)
    p.add_argument("--threshold-mm", type=float, default=10.)
    p.add_argument("--max-depth", type=int, choices=range(5), default=3)
    args = p.parse_args()
    blob = args.candidate.read_bytes() if args.candidate else build()[0]
    print(json.dumps(audit(blob, args.threshold_mm, args.max_depth), indent=2, allow_nan=False))
