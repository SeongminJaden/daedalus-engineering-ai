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


def roller_profiles(path, axes, face_width_m=None):
    mesh = trimesh.load_scene(path, process=False).to_mesh()
    segments = trimesh.intersections.mesh_plane(mesh, [0, 0, 1], [0, 0, -0.2])
    slab_points = None
    if face_width_m is not None:
        low, high = -0.2 - face_width_m / 2, -0.2 + face_width_m / 2
        vertices = mesh.vertices
        # A clipped triangle has only original vertices and edge/plane intersections.
        inside = vertices[(vertices[:, 2] >= low) & (vertices[:, 2] <= high)]
        ends = [trimesh.intersections.mesh_plane(mesh, [0, 0, 1], [0, 0, z])
                for z in (low, high)]
        slab_points = np.vstack([inside, *(end.reshape(-1, 3) for end in ends)])[:, :2]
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
        if slab_points is not None:
            local_vertices = slab_points - axis
            points = local_vertices[np.linalg.norm(local_vertices, axis=1) < 0.024]
        yield points * 1000


def measure(path, axes, face_width_m=None):
    rows = [point_support_range(points) for points in roller_profiles(path, axes, face_width_m)]
    return dict(sha256=hashlib.sha256(path.read_bytes()).hexdigest(), profiles=rows)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("directory", type=Path)
    cli.add_argument("--wide-follower", action="store_true",
                     help="Cover the central 300 mm of the roller with a flat follower")
    args = cli.parse_args()
    directory = args.directory
    width = 0.300 if args.wide_follower else None
    manifest = json.loads((directory / "manifest.json").read_text())
    axes = sorted(c[:2] for c in manifest["anchors"]["roller"]["bounds_centers_m"])
    source = measure(directory / "workcell.glb", axes, width)
    if source["sha256"] != manifest["sha256"]:
        cli.error("Source digest differs from workcell manifest")
    decoded = measure(directory / "decoded.glb", axes, width)
    details = {"follower_width_m": width} if width is not None else {}
    print(json.dumps(dict(**details, job=400, axes_xy_m=axes, z_m=-0.2, selection_radius_mm=24,
                          source=source, decoded=decoded), indent=2, allow_nan=False))
