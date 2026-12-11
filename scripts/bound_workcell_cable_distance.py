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


def inspect(path):
    scene = trimesh.load_scene(path, process=False)
    names = [f"cable-{i}" for i in range(8)]
    meshes = {name: [] for name in names}
    for mesh in scene.dump():
        name = mesh.metadata.get("name")
        if name in meshes:
            meshes[name].append(mesh.vertices)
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
    args = parser.parse_args()
    print(json.dumps(dict(source=inspect(args.source), export=inspect(args.export)), indent=2))
