"""Count edge incidences before and after grouping identical world positions."""
import argparse
import hashlib
import io
import json
from pathlib import Path

import numpy as np
import trimesh


def incidence(faces):
    edges = trimesh.geometry.faces_to_edges(faces)
    forward = edges[:, 0] < edges[:, 1]
    edges.sort(axis=1)
    pairs, inverse, counts = np.unique(edges, axis=0, return_inverse=True, return_counts=True)
    forward_counts = np.bincount(inverse.reshape(-1), weights=forward)
    conflicts = (counts == 2) & (forward_counts != 1) & (pairs[:, 0] != pairs[:, 1])
    return dict(single=int(np.count_nonzero(counts == 1)),
                same_direction_pairs=int(np.count_nonzero(conflicts)),
                paired=int(np.count_nonzero(counts == 2)),
                over_two=int(np.count_nonzero(counts > 2)),
                collapsed_faces=int(np.count_nonzero(np.any(np.diff(np.sort(faces, axis=1)) == 0, axis=1))))


def shell_volumes(positions, faces):
    """Keep face orientation and withhold volumes for open or inconsistent components."""
    mesh = trimesh.Trimesh(vertices=positions, faces=faces, process=False)
    components = mesh.split(only_watertight=False, repair=False)
    volumes = []
    for part in components:
        if part.is_watertight and part.is_winding_consistent and np.all(part.area_faces > 0):
            volumes.append(float(part.volume * 1e9))
    return dict(signed_mm3=sorted(volumes), excluded_components=len(components) - len(volumes))


def audit(path, *, shells=False):
    blob = path.read_bytes()
    mesh = trimesh.load_scene(io.BytesIO(blob), file_type="glb", process=False).to_mesh()
    if not len(mesh.faces) or not np.isfinite(mesh.vertices).all():
        raise ValueError("Expected finite, nonempty triangle geometry")
    positions, inverse = np.unique(mesh.vertices, axis=0, return_inverse=True)
    grouped_faces = inverse.reshape(-1)[mesh.faces]
    report = dict(sha256=hashlib.sha256(blob).hexdigest(), triangles=len(mesh.faces),
                indexed_vertices=len(mesh.vertices), distinct_positions=len(positions),
                indexed=incidence(mesh.faces), grouped=incidence(grouped_faces))
    if shells:
        report["shells"] = shell_volumes(positions, grouped_faces)
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("glb", type=Path, nargs="+")
    parser.add_argument("--shells", action="store_true",
                        help="Measure closed shell volumes after grouping (requires scipy or networkx)")
    args = parser.parse_args()
    print(json.dumps([audit(path, shells=args.shells) for path in args.glb], indent=2))
