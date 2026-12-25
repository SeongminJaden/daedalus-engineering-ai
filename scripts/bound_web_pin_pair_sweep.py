"""Bound separation between the two moving workcell pins over linear keyframes."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

from scripts.audit_complex_workcell_motion_return import tracks
from scripts.audit_web_screen_clearance import triangle_gap
from scripts.audit_web_visibility_return import at_time, geometry
from scripts.bound_web_screen_sweep import interval_bound, sample_times
from scripts.prepare_complex_workcell_motion import TRACKS, build


def surface_gap(a, b):
    """Minimum triangle-surface distance, pruning with axis-aligned bounds."""
    a, b = np.asarray(a), np.asarray(b)
    if (a.ndim != 3 or b.ndim != 3 or a.shape[1:] != (3, 3) or b.shape[1:] != (3, 3)
            or not len(a) or not len(b) or not np.isfinite(a).all() or not np.isfinite(b).all()
            or len(a)*len(b) > 50_000):
        raise ValueError("Expected finite triangles within the pair budget")
    delta = np.maximum(np.maximum(a.min(axis=1)[:, None, :] - b.max(axis=1)[None, :, :],
                                  b.min(axis=1)[None, :, :] - a.max(axis=1)[:, None, :]), 0)
    lower = np.linalg.norm(delta, axis=2)
    best = float("inf")
    for flat in np.argsort(lower, axis=None):
        i, j = np.unravel_index(flat, lower.shape)
        if lower[i, j] >= best:
            break
        best = min(best, triangle_gap(a[i], b[j]))
        if best == 0:
            break
    return best


def bound(blob, subdivisions=1):
    motion = tracks(blob)
    times = sample_times(motion, subdivisions)
    if times is None or any(motion[name] is None for name in TRACKS):
        return dict(status="unresolved", reason="pin_transform_or_keyframe_budget")
    try:
        scene = geometry(blob)
    except ValueError as exc:
        return dict(status="unresolved", reason=str(exc))
    names = tuple(TRACKS)
    gaps = []
    for t in times:
        pins = at_time(scene, t)[1]
        gaps.append(surface_gap(pins[names[0]][1], pins[names[1]][1])*1000)

    def position(name, t):
        _, keys, xyz = motion[name]
        return np.array([np.interp(t, keys, xyz[:, i]) for i in range(3)])

    intervals = []
    for i, (a, b) in enumerate(zip(times, times[1:])):
        relative = lambda t: position(names[0], t) - position(names[1], t)
        travel = float(np.linalg.norm(relative(b)-relative(a))*1000)
        intervals.append(dict(start_s=a, end_s=b, relative_travel_mm=travel,
                              start_gap_mm=gaps[i], end_gap_mm=gaps[i+1],
                              lower_bound_mm=interval_bound(gaps[i], gaps[i+1], travel)))
    source, _ = build()
    return dict(schema="daedalus.web_pin_pair_sweep.v1", status="bounded",
                source_sha256=hashlib.sha256(source).hexdigest(),
                supplied_sha256=hashlib.sha256(blob).hexdigest(), nodes=list(names),
                intervals=intervals, minimum_lower_bound_mm=min(r["lower_bound_mm"] for r in intervals),
                scope="Triangle-surface separation of the two named rigid pins only. Relative "
                      "linear translation gives a conservative interval bound. Zero is inconclusive; "
                      "solid containment, other pairs and service output remain unassessed.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate", type=Path, nargs="?")
    parser.add_argument("--subdivisions", type=int, choices=(1, 2, 4), default=1)
    args = parser.parse_args()
    source, _ = build()
    print(json.dumps(bound(args.candidate.read_bytes() if args.candidate else source,
                           args.subdivisions), indent=2, allow_nan=False))
