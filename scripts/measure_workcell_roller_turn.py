"""Measure the rotational support excursion of each archived workcell roller."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
import trimesh

from scripts.measure_roller_turn import point_support_range


def measure(path, axes):
    mesh = trimesh.load_scene(path, process=False).to_mesh()
    segments = trimesh.intersections.mesh_plane(mesh, [0, 0, 1], [0, 0, -0.2])
    rows = []
    for axis in axes:
        local = segments[:, :, :2] - axis
        profile = local[np.all(np.linalg.norm(local, axis=2) < 0.024, axis=1)]
        points = profile.reshape(-1, 2)
        # Merge endpoints to 1 nm only for the closed-loop check.
        nodes, inverse = np.unique(points.round(9), axis=0, return_inverse=True)
        edges = inverse.reshape(-1, 2)
        graph = coo_matrix((np.ones(len(edges)), edges.T), shape=(len(nodes), len(nodes)))
        if (not len(points) or not np.all(np.bincount(inverse.ravel()) == 2)
                or connected_components(graph, directed=False, return_labels=False) != 1):
            raise ValueError(f"Expected one closed roller profile at {axis}")
        rows.append(point_support_range(points * 1000))
    return dict(sha256=hashlib.sha256(path.read_bytes()).hexdigest(), profiles=rows)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("directory", type=Path)
    directory = cli.parse_args().directory
    manifest = json.loads((directory / "manifest.json").read_text())
    axes = sorted(c[:2] for c in manifest["anchors"]["roller"]["bounds_centers_m"])
    source = measure(directory / "workcell.glb", axes)
    if source["sha256"] != manifest["sha256"]:
        cli.error("Source digest differs from workcell manifest")
    decoded = measure(directory / "decoded.glb", axes)
    print(json.dumps(dict(job=400, axes_xy_m=axes, z_m=-0.2, selection_radius_mm=24,
                          source=source, decoded=decoded), indent=2, allow_nan=False))
