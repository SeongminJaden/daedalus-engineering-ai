"""Compare per-node triangle connectivity in a local high-detail workcell GLB."""
import argparse
import hashlib
import io
import json
from pathlib import Path

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
import trimesh

from scripts.prepare_complex_workcell_motion import SOURCE, SHA

WELD_M = 1e-7


def topology(mesh):
    vertices, faces = np.asarray(mesh.vertices), np.asarray(mesh.faces)
    if not len(faces) or not np.isfinite(vertices).all():
        raise ValueError("Empty or nonfinite mesh")
    # Quantized coordinates join duplicated GLB seam vertices within each mesh.
    _, inverse = np.unique(np.rint(vertices / WELD_M).astype(np.int64), axis=0, return_inverse=True)
    f = inverse[faces]
    valid = (f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 2] != f[:, 0])
    if not valid.any():
        raise ValueError("No nondegenerate triangles")
    f = f[valid]
    edges = np.sort(np.concatenate((f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]])), axis=1)
    edges, counts = np.unique(edges, axis=0, return_counts=True)
    used = np.unique(f)
    edges = np.searchsorted(used, edges)
    graph = coo_matrix((np.ones(len(edges), dtype=np.uint8), (edges[:, 0], edges[:, 1])),
                       shape=(len(used), len(used))).tocsr()
    components, _ = connected_components(graph, directed=False)
    return dict(triangles=len(faces), welded_used_vertices=len(used), components=int(components),
                boundary_edges=int(np.sum(counts == 1)), nonmanifold_edges=int(np.sum(counts > 2)),
                degenerate_triangles=int(np.sum(~valid)))


def inspect(blob):
    scene = trimesh.load_scene(io.BytesIO(blob), file_type="glb", process=False)
    rows = {}
    for node in sorted(scene.graph.nodes_geometry):
        if node in rows:
            raise ValueError("Ambiguous node name")
        _, geom = scene.graph[node]
        rows[node] = topology(scene.geometry[geom])
    if not rows:
        raise ValueError("No mesh nodes")
    return rows


def compare(candidate):
    source = SOURCE.read_bytes()
    if hashlib.sha256(source).hexdigest() != SHA:
        raise ValueError("Source digest mismatch")
    a, b = inspect(source), inspect(candidate)
    shared = sorted(a.keys() & b.keys())
    changes = {n: dict(source=a[n], candidate=b[n]) for n in shared if a[n] != b[n]}
    return dict(schema="daedalus.workcell_topology.v1", source_sha256=SHA,
                candidate_sha256=hashlib.sha256(candidate).hexdigest(), weld_grid_m=WELD_M,
                source_nodes=len(a), candidate_nodes=len(b), source_topology=a, missing_nodes=sorted(a.keys()-b.keys()),
                added_nodes=sorted(b.keys()-a.keys()), changed_nodes=changes,
                scope="Local-coordinate per-node quantized edge connectivity. Names require stable identity. "
                      "Triangle count changes are expected under simplification. No geometric clearance certification.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate", type=Path, nargs="?", help="Local returned GLB; defaults to source control")
    args = parser.parse_args()
    blob = args.candidate.read_bytes() if args.candidate else SOURCE.read_bytes()
    print(json.dumps(compare(blob), indent=2, allow_nan=False))
