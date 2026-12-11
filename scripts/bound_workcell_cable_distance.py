"""Bound the full-mesh 3-D distance between each pair of adjacent workcell cables."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree
import trimesh


def bounds(a, b):
    """A separating Z slab bounds distance below; any surface vertex pair bounds it above."""
    distances, neighbors = cKDTree(a).query(b)
    j = int(np.argmin(distances))
    i = int(neighbors[j])
    separation = max(0., a[:, 2].min() - b[:, 2].max(), b[:, 2].min() - a[:, 2].max())
    return dict(lower_mm=1000 * float(separation), upper_mm=1000 * float(distances[j]),
                witness_xyz_m=[a[i].tolist(), b[j].tolist()])


def surface_vertices(mesh, x_span_m):
    if x_span_m is None:
        return mesh.vertices
    start, end = x_span_m
    if not np.isfinite(x_span_m).all() or start >= end:
        raise ValueError("Expected an increasing finite X interval in metres")
    v = mesh.vertices
    # Every clipped triangle vertex is original or lies on one of the two cut planes.
    points = [v[(v[:, 0] >= start) & (v[:, 0] <= end)]]
    for x in x_span_m:
        segments = trimesh.intersections.mesh_plane(mesh, [1, 0, 0], [x, 0, 0])
        points.append(segments.reshape(-1, 3))
    clipped = np.vstack(points)
    if not len(clipped):
        raise ValueError("No cable surface inside the selected X interval")
    return clipped


def inspect(path, x_span_m=None):
    scene = trimesh.load_scene(path, process=False)
    names = [f"cable-{i}" for i in range(8)]
    meshes = {name: [] for name in names}
    for mesh in scene.dump():
        name = mesh.metadata.get("name")
        if name in meshes:
            meshes[name].append(surface_vertices(mesh, x_span_m))
    if any(len(parts) != 1 for parts in meshes.values()):
        raise ValueError("Expected one world-space mesh for each of eight named cables")
    pairs = [dict(cables=[a, b], **bounds(meshes[a][0], meshes[b][0]))
             for a, b in zip(names, names[1:])]
    return dict(sha256=hashlib.sha256(path.read_bytes()).hexdigest(), pairs=pairs,
                smallest_gap_bounds_mm=[min(p[k] for p in pairs) for k in ("lower_mm", "upper_mm")])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("export", type=Path)
    parser.add_argument("--x-span-m", nargs=2, type=float, metavar=("START", "END"))
    args = parser.parse_args()
    result = dict(source=inspect(args.source, args.x_span_m), export=inspect(args.export, args.x_span_m))
    if args.x_span_m is not None:
        result["x_span_m"] = args.x_span_m
    print(json.dumps(result, indent=2))
