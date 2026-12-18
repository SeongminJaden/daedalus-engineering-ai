"""Estimate inspection approach tilt from a four-ray depth stencil on each bushing."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.measure_roller_visibility import first_hits


def bushing_name(mesh):
    # Multiple scene nodes may share a mesh. Keep the placement identity.
    node = mesh.metadata.get("node", "")
    return node if node.startswith("bushing-") else mesh.metadata.get("name", "")


def bushings(path):
    result = {}
    for mesh in trimesh.load_scene(path, process=False).dump():
        name = bushing_name(mesh)
        if name.startswith("bushing-"):
            if name in result:
                raise ValueError("Ambiguous bushing placement")
            result[name] = mesh
    return result


def face_slopes(mesh, center, span_mm=1):
    if not np.isfinite(span_mm) or span_mm <= 0:
        raise ValueError("Stencil span must be positive and finite")
    span_m = span_mm / 1000
    # Offset the angular lattice from the tessellation seams.
    angles = 2*np.pi*(np.arange(16)+.5)/16
    x = center[0] + .015*np.cos(angles)
    z = center[1] + .015*np.sin(angles)
    dx = span_m * np.array([.5, -.5, 0, 0])
    dz = span_m * np.array([0, 0, .5, -.5])
    depths, _ = first_hits([("bushing", mesh)], 1, 1, x[:, None]+dx, z[:, None]+dz)
    if not np.isfinite(depths).all():
        raise ValueError("Inspection stencil missed the bushing")
    slope_x = (depths[:, 0]-depths[:, 1])/span_m
    slope_z = (depths[:, 2]-depths[:, 3])/span_m
    return np.column_stack([slope_x, slope_z])


def tilt(mesh, center, span_mm=1):
    slopes = face_slopes(mesh, center, span_mm)
    return np.rad2deg(np.arctan(np.hypot(slopes[:, 0], slopes[:, 1])))


def measure(directory, span_mm=1):
    source_path, export_path = (directory/name for name in ("workcell.glb", "decoded.glb"))
    source, exported = bushings(source_path), bushings(export_path)
    if set(source) != set(exported) or len(source) != 36:
        raise ValueError("Expected the same 36 named bushings in both meshes")
    rows = []
    for name, mesh in sorted(source.items()):
        center = mesh.bounds.mean(axis=0)[[0, 2]]
        for label, part in (("source", mesh), ("export", exported[name])):
            values = tilt(part, center, span_mm)
            rows.append(dict(name=name, variant=label, max_deg=float(values.max()),
                             samples_above_5_deg=int(np.sum(values > 5))))
    return dict(sha256={p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in (source_path, export_path)},
                samples_per_part=16, ring_radius_mm=15, stencil_span_mm=span_mm, per_part=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--span-mm", type=float, default=1, help="Distance between opposing depth rays (mm)")
    args = parser.parse_args()
    print(json.dumps(measure(args.directory, args.span_mm), indent=2))
