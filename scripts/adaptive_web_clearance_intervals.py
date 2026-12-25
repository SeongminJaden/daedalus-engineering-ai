"""Classify full-scene pin clearance intervals under an explicit local threshold."""
import argparse
from functools import lru_cache
import hashlib
import json
import math
from pathlib import Path

import numpy as np

from scripts.audit_web_visibility_return import at_time, geometry
from scripts.audit_web_workcell_static_clearance import SurfaceTree
from scripts.bound_web_screen_sweep import interval_bound, sample_times
from scripts.bound_web_workcell_static_sweep import rigid_scene
from scripts.prepare_complex_workcell_motion import TRACKS, build

MAX_EVALUATIONS = 160


def classify_interval(start_gap, end_gap, travel, threshold):
    if not math.isfinite(threshold) or threshold <= 0:
        raise ValueError("Expected a positive finite clearance threshold")
    lower = max(0., interval_bound(start_gap, end_gap, travel) - 1e-5)
    upper = max(start_gap, end_gap, (start_gap + end_gap + travel)/2) + 1e-5
    state = "above" if lower > threshold else "at_or_below" if upper <= threshold else "unresolved"
    return lower, upper, state


def audit(blob, threshold_mm=.5, max_depth=4):
    if (type(max_depth) is not int or not 0 <= max_depth <= 4
            or type(threshold_mm) not in (int, float) or not math.isfinite(threshold_mm) or threshold_mm <= 0):
        raise ValueError("Expected positive finite threshold and depth 0–4")
    source, _ = build()
    report = dict(schema="daedalus.web_adaptive_clearance.v1",
                  source_sha256=hashlib.sha256(source).hexdigest(),
                  supplied_sha256=hashlib.sha256(blob).hexdigest(),
                  threshold_mm=threshold_mm, max_depth=max_depth,
                  scope="Surface-distance intervals for rigid linear translations against the fixed "
                        "scene. Threshold is a local screen, not an engineering tolerance. "
                        "Zero distance cannot distinguish intended contact, crossing or containment.")
    try:
        rigid_scene(blob)
        scene = geometry(blob)
        fixed, _, motion = scene
        keys = sample_times(motion, 1)
        if keys is None or len(fixed) > 600_000:
            raise ValueError("Scene or keyframe budget exceeded")
        tree = SurfaceTree(fixed)
        samples, intervals = {}, []

        def sample(name, t):
            key = (name, t)
            if key not in samples:
                if len(samples) >= MAX_EVALUATIONS:
                    raise ValueError("Clearance evaluation budget exceeded")
                _, pins = at_time(scene, t)
                row = tree.gap(pins[name][1])
                if row["status"] != "measured":
                    raise ValueError("Triangle pair budget exceeded")
                samples[key] = row["gap_mm"]
            return samples[key]

        for name in TRACKS:
            _, times, xyz = motion[name]

            def position(t):
                return np.array([np.interp(t, times, xyz[:, i]) for i in range(3)])

            def visit(a, b, depth):
                lo, hi = sample(name, a), sample(name, b)
                travel = float(np.linalg.norm(position(b)-position(a))*1000)
                lower, upper, state = classify_interval(lo, hi, travel, threshold_mm)
                if state == "unresolved" and depth < max_depth:
                    mid = (a+b)/2
                    visit(a, mid, depth+1)
                    visit(mid, b, depth+1)
                else:
                    intervals.append(dict(node=name, start_s=a, end_s=b, depth=depth,
                                          start_gap_mm=lo, end_gap_mm=hi, travel_mm=travel,
                                          lower_bound_mm=lower, upper_bound_mm=upper, state=state))

            for a, b in zip(keys, keys[1:]):
                visit(a, b, 0)
        counts = {state: sum(r["state"] == state for r in intervals)
                  for state in ("above", "at_or_below", "unresolved")}
        return dict(report, status="measured", evaluations=len(samples), intervals=intervals,
                    interval_counts=counts)
    except (ValueError, KeyError, IndexError, TypeError) as exc:
        return dict(report, status="unresolved", reason=str(exc))


@lru_cache(maxsize=3)
def baseline(threshold_mm, max_depth):
    source, _ = build()
    return audit(source, threshold_mm, max_depth)


def compare(blob, threshold_mm=.5, max_depth=4):
    source, _ = build()
    reference = baseline(threshold_mm, max_depth)
    supplied = reference if blob == source else audit(blob, threshold_mm, max_depth)
    return dict(schema="daedalus.web_adaptive_clearance_comparison.v1",
                source_sha256=reference["source_sha256"], supplied_sha256=supplied["supplied_sha256"],
                status="measured" if reference["status"] == supplied["status"] == "measured" else "unresolved",
                source=reference, supplied=supplied)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("candidate", type=Path, nargs="?")
    p.add_argument("--threshold-mm", type=float, default=.5)
    p.add_argument("--max-depth", type=int, choices=range(5), default=4)
    args = p.parse_args()
    report = (compare(args.candidate.read_bytes(), args.threshold_mm, args.max_depth)
              if args.candidate else audit(build()[0], args.threshold_mm, args.max_depth))
    print(json.dumps(report, indent=2, allow_nan=False))
