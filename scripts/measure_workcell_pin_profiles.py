"""Measure closed axle-pin contours enclosing each nominal axis in the job 400 workcell."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.isolate_workcell_roller import STATIONS_Z_M


def enclosed_radius_mm(loop, axis):
    """Return distance to a closed contour with a nonzero winding about the axis."""
    if len(loop) < 4 or not np.array_equal(loop[0], loop[-1]):
        return None
    a, b = loop[:-1] - axis, loop[1:] - axis
    edges = b - a
    cross = a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]
    up = (a[:, 1] <= 0) & (b[:, 1] > 0) & (cross > 0)
    down = (a[:, 1] > 0) & (b[:, 1] <= 0) & (cross < 0)
    if up.sum() == down.sum():
        return None
    norm2 = np.sum(edges * edges, axis=1)
    t = np.divide(-np.sum(a * edges, axis=1), norm2, out=np.zeros_like(norm2), where=norm2 > 0)
    radius = np.linalg.norm(a + edges * t.clip(0, 1)[:, None], axis=1).min()
    return float(radius * 1000) if radius > 1e-12 else None


def measure(path):
    mesh = trimesh.load_scene(path, process=False).to_mesh()
    axes = [np.array([i * .05, .78]) for i in range(24)]
    rows = []
    for z in STATIONS_Z_M:
        cut = mesh.section(plane_normal=[0, 0, 1], plane_origin=[0, 0, z])
        loops = [cut.vertices[entity.points, :2] for entity in cut.entities] if cut is not None else []
        matches = []
        for i, axis in enumerate(axes):
            radii = [r for loop in loops if (r := enclosed_radius_mm(loop, axis)) is not None]
            if radii:
                matches.append(dict(roller=i, count=len(radii), boundary_radii_mm=sorted(radii)))
        rows.append(dict(z_m=z, enclosing_profiles=matches))
    return dict(sha256=hashlib.sha256(path.read_bytes()).hexdigest(), stations=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mesh", type=Path)
    print(json.dumps(measure(parser.parse_args().mesh), indent=2, allow_nan=False))
