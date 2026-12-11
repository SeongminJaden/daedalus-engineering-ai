"""Sample the highest roller surface on vertical lines at source-aligned XZ positions."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import trimesh


def top_y(segments, x):
    """Return the highest segment intersection, including projected vertical edges."""
    a, b = segments[:, 0], segments[:, 1]
    inside = (np.minimum(a[:, 0], b[:, 0]) <= x) & (x <= np.maximum(a[:, 0], b[:, 0]))
    a, b = a[inside], b[inside]
    if not len(a):
        return None
    dx = b[:, 0] - a[:, 0]
    crossing = dx != 0
    y = np.maximum(a[:, 1], b[:, 1])
    y[crossing] = a[crossing, 1] + (x - a[crossing, 0]) / dx[crossing] * (b[crossing, 1] - a[crossing, 1])
    return float(y.max())


def sample(path, xs):
    mesh = trimesh.load_scene(path, process=False).to_mesh()
    rows = {}
    for z in (-.05, -.2, -.35):
        segments = trimesh.intersections.mesh_plane(mesh, [0, 0, 1], [0, 0, z])
        rows[str(z)] = [top_y(segments, x) for x in xs]
    return dict(sha256=hashlib.sha256(path.read_bytes()).hexdigest(), top_y_m_by_z_m=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("source", type=Path)
    parser.add_argument("decoded", type=Path)
    args = parser.parse_args()
    manifest = json.loads(args.manifest.read_text())
    xs = sorted(c[0] for c in manifest["anchors"]["roller"]["bounds_centers_m"])
    source = sample(args.source, xs)
    if source["sha256"] != manifest["sha256"]:
        parser.error("Source file differs from the manifest")
    print(json.dumps(dict(job=400, x_m=xs, source=source, decoded=sample(args.decoded, xs)),
                     indent=2, allow_nan=False))
