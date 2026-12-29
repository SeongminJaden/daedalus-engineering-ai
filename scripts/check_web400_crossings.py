"""Strict nonadjacent edge/face crossings in the archived WEB 400 bushing."""
import hashlib
import json
from pathlib import Path
import sys

import numpy as np
import trimesh


def orient(a, b, c, d):
    x, y, z = (v - a for v in (b, c, d))
    return (x[0]*(y[1]*z[2] - y[2]*z[1]) + x[1]*(y[2]*z[0] - y[0]*z[2])
            + x[2]*(y[0]*z[1] - y[1]*z[0]))


def pierces(p, q, a, b, c):
    if orient(a, b, c, p) * orient(a, b, c, q) >= 0:
        return False
    sides = orient(p, q, a, b), orient(p, q, b, c), orient(p, q, c, a)
    return min(sides) > 0 or max(sides) < 0


def crossings(triangles):
    # Convert binary coordinates to a common exact integer grid before determinants.
    scale = max(float(x).as_integer_ratio()[1] for x in triangles.flat)
    grid = np.array([int(x*scale) for x in triangles.flat], dtype=object).reshape(triangles.shape)
    lo, hi = triangles.min(1), triangles.max(1)
    for i, t in enumerate(grid):
        overlap = ((lo[:i] <= hi[i]) & (hi[:i] >= lo[i])).all(1)
        for j in np.flatnonzero(overlap):
            u = grid[j]
            if (t[:, None] == u).all(2).any():
                continue
            if any(pierces(a[k-1], a[k], *b) for a, b in ((t, u), (u, t)) for k in range(3)):
                yield int(j), i


def check(path, role):
    records = json.loads(Path('docs/physical_ai/workcell-web-400.json').read_text())
    if hashlib.sha256(path.read_bytes()).hexdigest() != records['geometry'][role]['sha256']:
        raise ValueError('Expected the original WEB 400 pair')
    scene = trimesh.load_scene(path, process=False)
    pose, key = scene.graph['bushing-2-1']
    np.testing.assert_array_equal(pose, np.eye(4))
    return list(crossings(scene.geometry[key].triangles))


if __name__ == '__main__':
    for role, path in zip(('source', 'export'), sys.argv[1:], strict=True):
        print(role, check(Path(path), role))
