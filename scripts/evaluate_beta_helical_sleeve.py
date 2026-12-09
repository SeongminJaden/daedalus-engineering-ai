"""Measure a metre-scale helical sleeve GLB in the original Z-axis frame."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import trimesh


def cross(a, b):
    return a[..., 0] * b[..., 1] - a[..., 1] * b[..., 0]


def evaluate(path, *, first_stations=64):
    if not 1 <= first_stations <= 64:
        raise ValueError("Select between 1 and 64 original axial stations")
    mesh = trimesh.load_scene(path, process=False).to_mesh()
    if not 0 < len(mesh.faces) <= 10_000 or not np.isfinite(mesh.vertices).all():
        raise ValueError("Expected a finite triangle mesh with at most 10,000 faces")
    angles = (np.arange(768) + 0.5) * (2 * np.pi / 768)
    rays = np.column_stack((np.cos(angles), np.sin(angles)))
    minimum = np.inf
    ambiguous = 0
    for z in (np.arange(first_stations) + 0.5) * 0.001 / 64:
        segments = trimesh.intersections.mesh_plane(mesh, [0, 0, 1], [0, 0, z])
        if not len(segments):
            ambiguous += len(rays)
            continue
        start = segments[:, 0, :2]
        edge = segments[:, 1, :2] - start
        for i in range(0, len(rays), 32):
            ray = rays[i:i + 32, None, :]
            denominator = cross(ray, edge)
            with np.errstate(divide="ignore", invalid="ignore"):
                radius = cross(start, edge) / denominator
                fraction = cross(start, ray) / denominator
            hit = (fraction >= 0) & (fraction <= 1) & (radius > 0) & np.isfinite(radius)
            valid = hit.sum(axis=1) == 2
            ambiguous += int((~valid).sum())
            if valid.any():
                first = np.where(hit, radius, np.inf).min(axis=1)
                shaft = 4000 + 180 * np.cos(angles[i:i + 32] - 2 * np.pi * z / 0.001)
                minimum = min(minimum, float((first * 1e6 - shaft)[valid].min()))
    return dict(sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                rays=first_stations * 768, ambiguous_rays=ambiguous,
                sampled_min_gap_um=None if ambiguous else minimum,
                status="inconclusive" if ambiguous else "measured")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate", type=Path)
    parser.add_argument("--first-stations", type=int, default=64,
                        help="use the first N original stations, keeping their spacing (default: 64)")
    args = parser.parse_args()
    print(json.dumps(evaluate(args.candidate, first_stations=args.first_stations),
                     allow_nan=False, indent=2))
