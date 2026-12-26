"""Measure selected source surfaces at bounded translated-pin poses."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.audit_web_workcell_static_clearance import SurfaceTree
from scripts.compare_workcell_camera_exposure import checked_tracks
from scripts.prepare_complex_workcell_motion import SOURCE, SHA, TRACKS, build

TIMES = (0., .125, .25, .5, .75, 1.)
OBSTACLES = {name: ("rail-0", f"roller-0{i}") for i, name in enumerate(TRACKS)}


def compare(candidate, times=TIMES):
    times = tuple(times)
    if not times or len(times) > 9 or len(set(times)) != len(times) or any(
            not np.isfinite(t) or not 0 <= t <= 1 for t in times):
        raise ValueError("Expected up to nine distinct clip times")
    if len(candidate) > 256 * 1024 * 1024:
        raise ValueError("Candidate exceeds local size limit")
    source, _ = build()
    reference, supplied = checked_tracks(source), checked_tracks(candidate)
    scene = trimesh.load_scene(SOURCE, process=False)
    def triangles(name):
        transform, geom = scene.graph[name]
        mesh = scene.geometry[geom].copy()
        mesh.apply_transform(transform)
        return np.asarray(mesh.triangles)
    trees = {name: SurfaceTree(triangles(name)) for names in OBSTACLES.values() for name in names}
    rows, cache = [], {}
    for name, obstacles in OBSTACLES.items():
        pin = triangles(name)
        for time in times:
            for label, tracks in (("source", reference), ("candidate", supplied)):
                track = tracks[name]
                if track is None:
                    rows.append(dict(node=name, time_s=time, branch=label, status="unresolved"))
                    continue
                _, keys, xyz = track
                shift = np.array([np.interp(time, keys, xyz[:, i]) for i in range(3)])
                for obstacle in obstacles:
                    key = (name, obstacle, tuple(shift))
                    if key not in cache:
                        cache[key] = trees[obstacle].gap(pin + shift)
                    gap = cache[key]
                    rows.append(dict(node=name, obstacle=obstacle, time_s=time, branch=label,
                                     status=gap["status"], surface_gap_mm=gap.get("gap_mm"),
                                     tested_pairs=gap["tested_pairs"]))
    return dict(schema="daedalus.workcell_rail_surface_samples.v1", source_sha256=SHA,
                candidate_sha256=hashlib.sha256(candidate).hexdigest(), times_s=list(times), rows=rows,
                scope="Unsigned source pin-to-selected-rail/roller surface distances at sampled times. "
                      "Candidate translations are applied to source geometry only. No solid containment, "
                      "continuous contact, returned mesh identity or service provenance is established.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate", type=Path, nargs="?")
    args = parser.parse_args()
    source, frozen = build()
    result = compare(args.candidate.read_bytes()) if args.candidate else dict(
        identical=compare(source), frozen=compare(frozen))
    print(json.dumps(result, indent=2, allow_nan=False))
