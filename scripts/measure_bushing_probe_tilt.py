"""Estimate inspection approach tilt from a four-ray depth stencil on each bushing."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.measure_roller_visibility import first_hits


def bushings(path):
    return {mesh.metadata["name"]: mesh for mesh in trimesh.load_scene(path, process=False).dump()
            if mesh.metadata["name"].startswith("bushing-")}


def tilt(mesh, center):
    # Offset the angular lattice from the tessellation seams.
    angles = 2*np.pi*(np.arange(16)+.5)/16
    x = center[0] + .015*np.cos(angles)
    z = center[1] + .015*np.sin(angles)
    dx = np.array([.0005, -.0005, 0, 0])
    dz = np.array([0, 0, .0005, -.0005])
    depths, _ = first_hits([("bushing", mesh)], 1, 1, x[:, None]+dx, z[:, None]+dz)
    if not np.isfinite(depths).all():
        raise ValueError("Inspection stencil missed the bushing")
    slope_x = (depths[:, 0]-depths[:, 1])/.001
    slope_z = (depths[:, 2]-depths[:, 3])/.001
    return np.rad2deg(np.arctan(np.hypot(slope_x, slope_z)))


def measure(directory):
    source_path, export_path = (directory/name for name in ("workcell.glb", "decoded.glb"))
    source, exported = bushings(source_path), bushings(export_path)
    if set(source) != set(exported) or len(source) != 36:
        raise ValueError("Expected the same 36 named bushings in both meshes")
    rows = []
    for name, mesh in sorted(source.items()):
        center = mesh.bounds.mean(axis=0)[[0, 2]]
        for label, part in (("source", mesh), ("export", exported[name])):
            values = tilt(part, center)
            rows.append(dict(name=name, variant=label, max_deg=float(values.max()),
                             samples_above_5_deg=int(np.sum(values > 5))))
    return dict(sha256={p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in (source_path, export_path)},
                samples_per_part=16, ring_radius_mm=15, stencil_span_mm=1, per_part=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    print(json.dumps(measure(args.directory), indent=2))
