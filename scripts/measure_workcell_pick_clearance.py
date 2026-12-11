"""Measure clearance around a coaxial gripper envelope approaching each bushing."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.measure_workcell_depth import face_clearance

# Lowest gripper surface during approach, and a plane above the highest rim.
SLAB_Y_M = (.760, .840)
WINDOW_M = .060


def measure(scene, centers):
    pieces = scene.dump()
    names = [m.metadata["name"] for m in pieces]
    bounds = np.array([m.bounds for m in pieces])
    rows = []
    for name, center in centers.items():
        if names.count(name) != 1:
            raise ValueError(f"Expected exactly one mesh for {name}")
        x, z = center
        lo = np.array([x - WINDOW_M, SLAB_Y_M[0], z - WINDOW_M])
        hi = np.array([x + WINDOW_M, SLAB_Y_M[1], z + WINDOW_M])
        hits = [i for i in np.flatnonzero(((bounds[:, 1] >= lo) & (bounds[:, 0] <= hi)).all(axis=1))
                if names[i] != name]
        if not hits:
            raise ValueError(f"No surrounding surface within the search window for {name}")
        triangles = [pieces[i].triangles for i in hits]
        nearest = face_clearance(np.concatenate(triangles), center, *SLAB_Y_M, window=WINDOW_M)
        owner = np.searchsorted(np.cumsum([len(t) for t in triangles]), nearest["face_index"], side="right")
        rows.append(dict(target=name, axis_xz_m=center, obstacle=names[hits[owner]],
                         radius_mm=nearest["radius_mm"], witness_xyz_m=nearest["witness_xyz_m"]))
    return rows


def compare(source, export):
    scene = trimesh.load_scene(source, process=False)
    centers = {m.metadata["name"]: m.bounds.mean(axis=0)[[0, 2]].tolist() for m in scene.dump()
               if m.metadata["name"].startswith("bushing-")}
    if len(centers) != 36:
        raise ValueError("Expected 36 distinct source bushings")
    centers = dict(sorted(centers.items()))
    return dict(job=400, slab_y_m=SLAB_Y_M, source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
                export_sha256=hashlib.sha256(export.read_bytes()).hexdigest(), source=measure(scene, centers),
                export=measure(trimesh.load_scene(export, process=False), centers))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("export", type=Path)
    args = parser.parse_args()
    print(json.dumps(compare(args.source, args.export), indent=2, allow_nan=False))
