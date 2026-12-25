"""Compare spatial boundaries of a stress surface and one supplied GLB."""
import argparse
import json
from pathlib import Path

import numpy as np

from scripts.audit_app_stress_texture import digest, reference, surface
from scripts.audit_app_surface_topology import SOURCE, topology

TOLERANCE_MM = 0.1
MAX_EDGES = 8192


def boundary_segments(mesh):
    welded = mesh.copy()
    welded.merge_vertices(merge_tex=True, merge_norm=True)
    faces = np.asarray(welded.faces)
    edges = np.sort(np.concatenate((faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]])), axis=1)
    unique, counts = np.unique(edges, axis=0, return_counts=True)
    selected = unique[counts == 1]
    if not 0 < len(selected) <= MAX_EDGES or np.any(counts > 2):
        raise ValueError("Expected a bounded manifold surface with an open boundary")
    segments = np.asarray(welded.vertices)[selected]
    if not np.isfinite(segments).all() or np.any(np.linalg.norm(segments[:, 1]-segments[:, 0], axis=1) == 0):
        raise ValueError("Invalid boundary segments")
    return segments


def directed_distance(source, target):
    """Sample vertices and edge midpoints against the target line segments."""
    points = np.concatenate((source[:, 0], source[:, 1], source.mean(axis=1)))
    start = target[:, 0]
    delta = target[:, 1]-start
    length2 = np.sum(delta*delta, axis=1)
    maximum = 0.
    for i in range(0, len(points), 64):
        rel = points[i:i+64, None, :] - start[None, :, :]
        u = np.clip(np.einsum("ijk,jk->ij", rel, delta)/length2, 0, 1)
        distance2 = np.sum((rel-u[:, :, None]*delta[None, :, :])**2, axis=2)
        maximum = max(maximum, float(np.sqrt(distance2.min(axis=1)).max()))
    return maximum*1000


def compare(name, candidate):
    source = reference(name)
    report = dict(schema="daedalus.app_boundary_registration.v1", source_sha256=digest(source),
                  supplied_sha256=digest(candidate), tolerance_mm=TOLERANCE_MM,
                  scope="Bidirectional vertex and midpoint distance to boundary segments. "
                        "Finite samples do not establish continuous surface fidelity.")
    try:
        a, _, _ = surface(source)
        b, _, _ = surface(candidate)
        sa, sb = boundary_segments(a), boundary_segments(b)
        forward, reverse = directed_distance(sa, sb), directed_distance(sb, sa)
        maximum = max(forward, reverse)
        report.update(source_edges=len(sa), supplied_edges=len(sb), source_to_supplied_mm=forward,
                      supplied_to_source_mm=reverse, max_distance_mm=maximum,
                      status="within_screen" if maximum <= TOLERANCE_MM else "outside_screen")
    except (ValueError, KeyError, IndexError, TypeError) as exc:
        report.update(status="unresolved", reason=str(exc))
    return report


def notch_control(blob):
    """Remove one boundary triangle while keeping a single disk-like surface."""
    mesh, _, _ = surface(blob)
    welded = mesh.copy()
    welded.merge_vertices(merge_tex=True, merge_norm=True)
    faces = np.asarray(welded.faces)
    edges = np.sort(np.stack((faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]), axis=1), axis=2)
    _, inverse, counts = np.unique(edges.reshape(-1, 2), axis=0, return_inverse=True, return_counts=True)
    boundary_count = (counts[inverse].reshape(-1, 3) == 1).sum(axis=1)
    eligible = np.flatnonzero(boundary_count == 1)
    centers = np.asarray(welded.triangles_center)
    if not len(eligible) or len(mesh.faces) != len(welded.faces):
        raise ValueError("No eligible boundary face")
    index = int(eligible[np.argmin(np.linalg.norm(centers[eligible, :2]-[.5, 0], axis=1))])
    keep = np.ones(len(mesh.faces), dtype=bool)
    keep[index] = False
    mesh.update_faces(keep)
    return mesh.export(file_type="glb"), index


def audit():
    blob = reference(SOURCE)
    control, face = notch_control(blob)
    a, _, _ = surface(blob)
    b, _, _ = surface(control)
    return dict(schema="daedalus.app_boundary_control.v1", removed_face=face,
                source_topology=topology(a), control_topology=topology(b),
                identity=compare(SOURCE, blob), notch=compare(SOURCE, control))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", default=SOURCE)
    parser.add_argument("candidate", nargs="?", type=Path)
    args = parser.parse_args()
    print(json.dumps(compare(args.source, args.candidate.read_bytes()) if args.candidate else audit(),
                     indent=2, allow_nan=False))
