"""Bound source-surface clearance over a specified translation window."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.audit_web_workcell_static_clearance import SurfaceTree
from scripts.compare_workcell_camera_exposure import checked_tracks
from scripts.measure_workcell_rail_surfaces import OBSTACLES
from scripts.prepare_complex_workcell_motion import SOURCE, SHA, TRACKS, build


def certify(tree, triangles, track, start, end, threshold_mm=1., max_samples=64):
    if (not np.isfinite([start, end, threshold_mm]).all() or not 0 <= start < end <= 1
            or threshold_mm <= 0 or type(max_samples) is not int or max_samples < 1):
        raise ValueError("Invalid window, threshold or sample budget")
    if track is None:
        return dict(status="unresolved", reason="missing_track", samples=[])
    mode, times, xyz = track
    times, xyz = np.asarray(times, dtype=float), np.asarray(xyz, dtype=float)
    if (mode not in ("static", "linear") or times.ndim != 1 or not len(times)
            or xyz.shape != (len(times), 3) or not np.isfinite(times).all()
            or not np.isfinite(xyz).all() or np.any(np.diff(times) <= 0)):
        raise ValueError("Invalid track")
    def offset(t):
        return np.array([np.interp(t, times, xyz[:, i]) for i in range(3)])
    samples = {}
    def sample(t):
        if t not in samples:
            if len(samples) >= max_samples:
                return None
            row = tree.gap(triangles + offset(t))
            if row["status"] != "measured":
                return None
            samples[t] = row["gap_mm"]
        return samples[t]
    def finish(status, **extra):
        return dict(status=status, samples=[dict(time_s=t, gap_mm=g) for t,g in sorted(samples.items())],
                    **extra)
    knots = sorted({start, end, *(float(t) for t in times if start < t < end)})
    stack = list(reversed(list(zip(knots, knots[1:]))))
    certified = []
    while stack:
        a,b = stack.pop()
        mid = (a+b)/2
        gap = sample(mid)
        if gap is None:
            return finish("unresolved", reason="sample_or_triangle_budget")
        if gap < threshold_mm:
            return finish("below_threshold", witness_time_s=mid, witness_gap_mm=gap)
        speed_mm_s = float(np.linalg.norm(offset(b)-offset(a))*1000/(b-a))
        # Distance between surfaces is 1-Lipschitz in translation.
        lower = max(0., gap - speed_mm_s*(b-a)/2 - 1e-8)
        if lower >= threshold_mm:
            certified.append(dict(start_s=a, end_s=b, lower_mm=lower))
        elif mid == a or mid == b:
            return finish("unresolved", reason="time_resolution")
        else:
            stack.extend([(mid,b),(a,mid)])
    return finish("bounded_above_threshold", lower_mm=min(r["lower_mm"] for r in certified),
                  intervals=certified)


def compare(candidate):
    if len(candidate)>256*1024*1024:
        raise ValueError("Candidate exceeds local size limit")
    source, _ = build()
    tracks = checked_tracks(candidate)
    scene = trimesh.load_scene(SOURCE, process=False)
    def triangles(name):
        transform, geom = scene.graph[name]
        mesh = scene.geometry[geom].copy()
        mesh.apply_transform(transform)
        return np.asarray(mesh.triangles)
    windows = list(zip(TRACKS, ((.25,.5),(.5,.75)), strict=True))
    rows = []
    for name,(start,end) in windows:
        pin = triangles(name)
        for obstacle in OBSTACLES[name]:
            row = certify(SurfaceTree(triangles(obstacle)), pin, tracks[name], start, end)
            rows.append(dict(node=name, obstacle=obstacle, window_s=[start,end], **row))
    return dict(schema="daedalus.workcell_rail_window.v1", source_geometry_sha256=SHA,
                reference_motion_sha256=hashlib.sha256(source).hexdigest(),
                candidate_sha256=hashlib.sha256(candidate).hexdigest(), threshold_mm=1.,
                rows=rows, service_provenance_verified=False,
                scope="Conservative translation-only surface-distance bounds for selected source "
                      "meshes and dwell windows. Other obstacles, solid containment, returned "
                      "geometry and physical contact are unverified.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate", type=Path, nargs="?")
    args = parser.parse_args()
    source, frozen = build()
    result = compare(args.candidate.read_bytes()) if args.candidate else dict(
        identical=compare(source), frozen=compare(frozen))
    print(json.dumps(result, indent=2, allow_nan=False))
