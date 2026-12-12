"""Support height of the job 405 roller midsection during a rigid revolution."""
import argparse
import json
from pathlib import Path

import numpy as np
from scipy.spatial import ConvexHull
from trimesh.intersections import mesh_plane

from scripts.measure_roller_visibility import load_inputs


def support_range(parts, axis_xy, z):
    sections = [mesh_plane(mesh, [0, 0, 1], [0, 0, z]) for _, mesh in parts]
    points = (np.concatenate(sections).reshape(-1, 3)[:, :2] - axis_xy) * 1000
    return point_support_range(points)


def point_support_range(points):
    """Continuous extrema of planar support for axis-relative points in mm."""
    hull = ConvexHull(points)
    # For an axis inside the hull, the smallest support is the nearest
    # hull edge and the largest support is the farthest hull vertex.
    minimum = float(min(-hull.equations[:, -1]))
    if minimum <= 0:
        raise ValueError("Roller axis lies outside its midsection")
    vertices = points[hull.vertices]
    maximum = float(max(np.linalg.norm(vertices, axis=1)))
    angles = np.linspace(0, 2 * np.pi, 4096, endpoint=False)
    sampled = (vertices @ np.array([np.cos(angles), np.sin(angles)])).max(axis=0)
    return dict(min_mm=minimum, max_mm=maximum, excursion_mm=maximum - minimum,
                sampled_min_mm=float(sampled.min()), sampled_max_mm=float(sampled.max()))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("directory", type=Path)
    args = cli.parse_args()
    parts, digests = load_inputs(args.directory)
    manifest = json.loads((args.directory / "manifest.json").read_text())
    if digests["source"] != manifest["sha256"]:
        cli.error("Source digest differs from manifest")
    axis = manifest["axis_xy_m"]
    z = -0.2
    print(json.dumps(dict(job=405, sha256=digests, axis_xy_m=axis, z_m=z,
                          sampled_angles=4096,
                          support={name: support_range(meshes, axis, z) for name, meshes in parts.items()}),
                     indent=2, allow_nan=False))
