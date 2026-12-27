"""Compare welded surface invariants on identity workcell bushing nodes."""
import argparse
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts import audit_workcell_topology as topology
from scripts import study_workcell_packed_material as material


def invariants(triangles):
    triangles = np.asarray(triangles, dtype=float)
    if (triangles.ndim != 3 or triangles.shape[1:] != (3, 3) or not 0 < len(triangles) <= 100_000
            or not np.isfinite(triangles).all()):
        raise ValueError("Expected bounded finite triangles")
    vertices = triangles.reshape(-1, 3)
    faces = np.arange(len(vertices)).reshape(-1, 3)
    mesh = trimesh.Trimesh(vertices=vertices, faces=faces, process=False)
    result = topology.topology(mesh)
    quantized, inverse = np.unique(np.rint(vertices / topology.WELD_M).astype(np.int64),
                                   axis=0, return_inverse=True)
    welded = inverse[faces]
    valid = ((welded[:, 0] != welded[:, 1]) & (welded[:, 1] != welded[:, 2]) &
             (welded[:, 2] != welded[:, 0]))
    f = welded[valid]
    edges = np.sort(np.concatenate((f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]])), axis=1)
    edges, counts = np.unique(edges, axis=0, return_counts=True)
    boundary = edges[counts == 1]
    lengths = np.linalg.norm((quantized[boundary[:, 0]]-quantized[boundary[:, 1]]) * topology.WELD_M, axis=1)
    area = np.linalg.norm(np.cross(triangles[:, 1]-triangles[:, 0],
                                   triangles[:, 2]-triangles[:, 0]), axis=1).sum()/2
    return dict(result, euler=int(result["welded_used_vertices"]-len(edges)+len(f)),
                boundary_length_m=float(lengths.sum()), surface_area_m2=float(area))


def compare(source, candidate):
    a, ab = material.parse(source)
    b, bb = material.parse(candidate)
    rows = {}
    for name in material.texture.bank.NAMES[:12]:
        x = invariants(material.binding(a, ab, name)[0])
        y = invariants(material.binding(b, bb, name)[0])
        keys = ("components", "euler", "nonmanifold_edges", "degenerate_triangles")
        rows[name] = dict(source=x, candidate=y, invariant_changes=[k for k in keys if x[k] != y[k]],
                          boundary_length_change_m=y["boundary_length_m"]-x["boundary_length_m"],
                          area_change_m2=y["surface_area_m2"]-x["surface_area_m2"])
    return dict(schema="daedalus.workcell_surface_topology.v1", source_sha256=material.digest(source),
                candidate_sha256=material.digest(candidate), weld_grid_m=topology.WELD_M, nodes=rows,
                scope="Welded per-node surface invariants on identity root bushings. Equal invariants "
                      "do not prove equal geometry, orientation, clearance or solid containment.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate", type=Path)
    args = parser.parse_args()
    source, _ = material.build()
    print(json.dumps(compare(source, args.candidate.read_bytes()), indent=2, allow_nan=False))
