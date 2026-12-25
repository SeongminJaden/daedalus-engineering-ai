"""Detect a local hole that a sparse APP surface-height screen can miss."""
import io
import json

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
import trimesh

from scripts.audit_app_stress_texture import digest, reference, surface
from scripts.evaluate_app_surface import evaluate

SOURCE = "surface-128-512.glb"


def topology(mesh):
    # Weld coincident positions across UV/normal seams before counting edges.
    m = mesh.copy()
    m.merge_vertices(merge_tex=True, merge_norm=True)
    faces = np.asarray(m.faces)
    if not len(faces) or not np.isfinite(m.vertices).all():
        raise ValueError("Expected a finite nonempty surface")
    edges = np.sort(np.concatenate((faces[:,[0,1]], faces[:,[1,2]], faces[:,[2,0]])), axis=1)
    unique, counts = np.unique(edges, axis=0, return_counts=True)
    def components(pairs):
        if not len(pairs):
            return 0
        nodes, remap = np.unique(pairs, return_inverse=True)
        pairs = remap.reshape(-1,2)
        graph = coo_matrix((np.ones(len(pairs)), (pairs[:,0], pairs[:,1])), shape=(len(nodes),len(nodes)))
        return int(connected_components(graph, directed=False, return_labels=False))
    return dict(vertices=len(m.vertices), faces=len(faces), edges=len(unique),
                connected_components=components(unique), boundary_edges=int((counts==1).sum()),
                boundary_components=components(unique[counts==1]), nonmanifold_edges=int((counts>2).sum()),
                euler=int(len(m.vertices)-len(unique)+len(faces)))


def hole_control(blob):
    mesh, _, _ = surface(blob)
    centers = mesh.triangles_center
    idx = int(np.argmin(np.linalg.norm(centers[:,:2]-[.52,.52], axis=1)))
    mask = np.ones(len(mesh.faces), dtype=bool)
    mask[idx] = False
    mesh.update_faces(mask)
    return mesh.export(file_type="glb"), idx, centers[idx,:2].tolist()


def compare(name, candidate):
    """Compare topology invariants without requiring equal tessellation density."""
    blob = reference(name)
    source, _, _ = surface(blob)
    supplied, _, _ = surface(candidate)
    a, b = topology(source), topology(supplied)
    keys = ("connected_components", "boundary_components", "nonmanifold_edges", "euler")
    changed = [key for key in keys if a[key] != b[key]]
    return dict(schema="daedalus.app_surface_topology.v1", source_sha256=digest(blob),
                supplied_sha256=digest(candidate), source_topology=a, supplied_topology=b,
                changed_invariants=changed, status="outside_screen" if changed else "within_screen",
                scope="Welded mesh topology invariants only. Equal invariants do not establish equal geometry.")


def audit():
    blob = reference(SOURCE)
    changed, face, location = hole_control(blob)
    original, _, _ = surface(blob)
    candidate, _, _ = surface(changed)
    a, b = topology(original), topology(candidate)
    heights = evaluate(changed, reference_blob=blob)
    return dict(schema="daedalus.app_surface_topology_control.v1", source_sha256=digest(blob),
                control_sha256=digest(changed), removed_face=face, removed_centroid_xy_m=location,
                source_topology=a, control_topology=b, sampled_height=heights["source_comparison"],
                scope="Local single-face omission on a synthetic open surface. Topology uses welded "
                      "positions; sampled height and topology do not establish APP output or collision safety.")


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, allow_nan=False))
