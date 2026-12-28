"""Bound full perimeter displacement for the archived open height field."""
import io
import json

import numpy as np
from scipy.spatial import cKDTree
import trimesh

from scripts import screen_beta_volume_report as volume
from scripts.audit_app_boundary_registration import boundary_segments, directed_distance


def compare(a, b):
    if a.shape != b.shape:
        raise ValueError("Boundary counts differ")
    def graph(edges):
        points, inv = np.unique(edges.reshape(-1, 3), axis=0, return_inverse=True)
        pairs = inv.reshape(-1, 2)
        if not np.all(np.bincount(pairs.ravel()) == 2):
            raise ValueError("Expected closed boundary cycles")
        return points, pairs

    x, u = graph(a)
    y, v = graph(b)
    distances, mapping = cKDTree(y).query(x, k=2)
    if len(set(mapping[:, 0])) != len(y) or np.any(distances[:, 0] >= distances[:, 1]):
        raise ValueError("Boundary correspondence ambiguous")
    def edges(pairs):
        return set(map(tuple, np.sort(pairs, axis=1)))
    if edges(mapping[u, 0]) != edges(v):
        raise ValueError("Mapped edges do not match")
    # Along a matched edge the displacement is a convex combination of endpoint vectors.
    upper = float(distances[:, 0].max()*1000)
    lower = max(directed_distance(a, b), directed_distance(b, a))
    return dict(matched_edges=len(u), lower_mm=lower, upper_mm=upper)


def report():
    evidence = volume.pair(388)
    display = dict(job=388, source_sha256=evidence["meshes"]["source"]["sha256"],
                   returned_sha256=evidence["meshes"]["returned"]["sha256"],
                   volume_change_percent=-145454.310, volume_unavailable_reason="no closed source piece",
                   surface_p95_percent=.0088, area_change_percent=.012)
    segments = []
    for name in volume.PAIRS[388][1:]:
        raw = (volume.ROOT/"artifacts/beta"/name).read_bytes()
        scene = trimesh.load_scene(io.BytesIO(raw), file_type="glb", process=False)
        segments.append(boundary_segments(scene.to_mesh()))
    return dict(display=display, reviewed="2026-12-28",
                historical_status=volume.evaluate(evidence, display)["display_status"],
                perimeter=compare(*segments),
                scope="Fixed-frame symmetric boundary Hausdorff bounds. Historical QA transcription. "
                      "No current service rerun or material-volume inference.")


if __name__ == "__main__":
    print(json.dumps(report(), indent=2, allow_nan=False))
