"""Conservative continuous pin-to-static-instance bounds for the registered workcell."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.compare_workcell_camera_exposure import checked_tracks
from scripts.prepare_complex_workcell_motion import SOURCE, SHA, TRACKS, build
from scripts.screen_workcell_pin_separation import minimum_gap

STILL = ("static", [0.], [[0., 0., 0.]])


def bounds_for_scene():
    scene = trimesh.load_scene(SOURCE, process=False)
    pins, fixed = {}, {}
    for name in sorted(scene.graph.nodes_geometry):
        transform, geom = scene.graph[name]
        mesh = scene.geometry[geom].copy()
        mesh.apply_transform(transform)
        (pins if name in TRACKS else fixed)[name] = mesh.bounds
    if set(pins) != set(TRACKS) or not fixed:
        raise ValueError("Incomplete source scene")
    return pins, fixed


def sweep_box(box, track):
    mode, times, xyz = track
    times, xyz = np.asarray(times), np.asarray(xyz)
    if mode not in ("static", "linear") or xyz.shape != (len(times), 3) or not len(times):
        raise ValueError("Invalid track")
    if not np.isfinite(times).all() or not np.isfinite(xyz).all() or np.any(np.diff(times) <= 0):
        raise ValueError("Invalid track")
    shifts = np.column_stack([np.interp([0., 1., *times[(times > 0) & (times < 1)]], times, xyz[:, i])
                              for i in range(3)])
    return np.array([box[0] + shifts.min(axis=0), box[1] + shifts.max(axis=0)])


def overlap_intervals(box, bound, track):
    """Closed times when translated boxes overlap, including isolated touches."""
    box, bound = np.asarray(box, dtype=float), np.asarray(bound, dtype=float)
    _, times, xyz = track
    times, xyz = np.asarray(times, dtype=float), np.asarray(xyz, dtype=float)
    knots = sorted({0., 1., *(float(t) for t in times if 0 < t < 1)})
    def shift(t):
        return np.array([np.interp(t, times, xyz[:, i]) for i in range(3)])
    intervals = []
    for a, b in zip(knots, knots[1:]):
        # Both inequalities must hold on each axis.
        left = np.concatenate((box[1] + shift(a) - bound[0], bound[1] - box[0] - shift(a)))
        right = np.concatenate((box[1] + shift(b) - bound[0], bound[1] - box[0] - shift(b)))
        lo, hi = 0., 1.
        for initial, delta in zip(left, right-left):
            if delta > 0:
                lo = max(lo, -initial/delta)
            elif delta < 0:
                hi = min(hi, -initial/delta)
            elif initial < 0:
                lo, hi = 1., 0.
                break
        if lo <= hi:
            start, end = a + lo*(b-a), a + hi*(b-a)
            if intervals and start <= intervals[-1][1] + 1e-12:
                intervals[-1][1] = max(intervals[-1][1], end)
            else:
                intervals.append([float(start), float(end)])
    return intervals


def assess(pins, fixed, tracks):
    if set(pins) != set(tracks) or not fixed:
        raise ValueError("Incomplete correspondence")
    result = {}
    for name, box in pins.items():
        track = tracks[name]
        if track is None:
            result[name] = dict(status="unresolved")
            continue
        envelope = sweep_box(box, track)
        def lower(bound):
            delta = np.maximum(np.maximum(envelope[0]-bound[1], bound[0]-envelope[1]), 0)
            return float(np.linalg.norm(delta)*1000)
        ordered = sorted((lower(bound), key) for key, bound in fixed.items())
        best, overlaps = None, {}
        tested = 0
        for bound_mm, key in ordered:
            if best is not None and bound_mm > best["minimum_gap_mm"] + 1e-9:
                break
            row = minimum_gap(box, fixed[key], track, STILL)
            tested += 1
            if row["minimum_gap_mm"] <= 1e-9:
                overlaps[key] = overlap_intervals(np.asarray(box), np.asarray(fixed[key]), track)
            if best is None or row["minimum_gap_mm"] < best["minimum_gap_mm"]:
                best = dict(fixed_node=key, **row)
        result[name] = dict(status="bounded_model", **best, zero_bound_intervals_s=dict(sorted(overlaps.items())),
                            tested_pairs=tested, fixed_instances=len(fixed))
    return result


def compare(candidate):
    if len(candidate) > 256 * 1024 * 1024:
        raise ValueError("Candidate exceeds local size limit")
    source, _ = build()
    pins, fixed = bounds_for_scene()
    reference = assess(pins, fixed, checked_tracks(source))
    returned = assess(pins, fixed, checked_tracks(candidate))
    return dict(schema="daedalus.workcell_static_sweep.v1", source_sha256=SHA,
                candidate_sha256=hashlib.sha256(candidate).hexdigest(),
                source=reference, candidate=returned, service_provenance_verified=False,
                scope="Continuous translation bounds using source instance AABBs only. "
                      "Positive gaps lower-bound source surface separation. Zero bounds do not "
                      "establish contact. Returned geometry, other motion and hardware are unverified.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate", type=Path, nargs="?")
    args = parser.parse_args()
    source, frozen = build()
    output = compare(args.candidate.read_bytes()) if args.candidate else dict(
        identical=compare(source), frozen=compare(frozen))
    print(json.dumps(output, indent=2, allow_nan=False))
