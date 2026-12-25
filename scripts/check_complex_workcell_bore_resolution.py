"""Measure the source GLBs' mid-bore pin clearance at every registered bushing."""
import hashlib
import json
from pathlib import Path

import numpy as np
import trimesh

ROOT = Path(__file__).resolve().parents[1] / "docs/physical_ai"
PINS = {
    "complex-workcell-001.glb": "7b33ebebee27b6ade7a13edd6efe18b49d5091f15dc21d4ee1ae5533970a210b",
    "complex-workcell-002.glb": "e6d08990e13db08b46be728a7e1a78532b8223049aeb573d0eb4898b8b3ff032",
}


def bore_radius(segments, center):
    """Return exact minimum radial distance to the inner section's line segments."""
    points = np.asarray(segments)[:, :, [0, 2]] - center
    radii = np.linalg.norm(points, axis=2)
    inner = points[np.all((radii > .0098) & (radii < .0102), axis=1)]
    if len(inner) < 3:
        raise ValueError("Missing inner bore section")
    # A closed polygon is required. Round only for endpoint identity.
    edges = [tuple(map(tuple, edge)) for edge in np.round(inner, 8)]
    neighbors = {}
    for a, b in edges:
        neighbors.setdefault(a, []).append(b)
        neighbors.setdefault(b, []).append(a)
    if any(len(v) != 2 for v in neighbors.values()):
        raise ValueError("Open or branched bore section")
    start = next(iter(neighbors))
    previous, current, visited, polygon = None, start, set(), []
    while current not in visited:
        visited.add(current)
        polygon.append(current)
        options = neighbors[current]
        following = options[0] if options[0] != previous else options[1]
        previous, current = current, following
    if current != start or len(visited) != len(neighbors):
        raise ValueError("Disconnected bore section")
    polygon = np.asarray(polygon)
    successor = np.roll(polygon, -1, axis=0)
    angles = np.arctan2(polygon[:, 0]*successor[:, 1] - polygon[:, 1]*successor[:, 0],
                        np.einsum("ij,ij->i", polygon, successor))
    if not np.isclose(abs(angles.sum()), 2*np.pi, rtol=0, atol=1e-6):
        raise ValueError("Bore section does not enclose the axis")
    a, delta = inner[:, 0], inner[:, 1] - inner[:, 0]
    length2 = np.einsum("ij,ij->i", delta, delta)
    if np.any(length2 <= 0):
        raise ValueError("Degenerate bore segment")
    t = np.clip(-np.einsum("ij,ij->i", a, delta) / length2, 0, 1)
    return float(np.linalg.norm(a + t[:, None] * delta, axis=1).min())


def audit():
    cases = []
    roster = None
    for name, digest in PINS.items():
        path = ROOT / name
        if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            raise ValueError("Source hash mismatch")
        scene = trimesh.load_scene(path, process=False)
        nodes = sorted(n for n in scene.graph.nodes_geometry if n.startswith("bushing-"))
        if len(nodes) != 36 or (roster is not None and nodes != roster):
            raise ValueError("Bushing roster mismatch")
        roster = nodes
        rows = []
        for node in nodes:
            transform, geom = scene.graph[node]
            if not np.allclose(transform, np.eye(4), rtol=0, atol=1e-12):
                raise ValueError("Unexpected node transform")
            mesh = scene.geometry[geom]
            center = mesh.bounds.mean(axis=0)
            # Mid-height lies on the straight inner wall, away from chamfers.
            segments = trimesh.intersections.mesh_plane(mesh, [0, 1, 0], center)
            radius = bore_radius(segments, center[[0, 2]])
            rows.append(dict(name=node, center_xz_m=center[[0, 2]].tolist(),
                             radius_mm=radius * 1000, radial_clearance_um=(radius - .00998) * 1e6))
        cases.append(dict(file=name, sha256=digest, bushings=rows))
    for a, b in zip(cases[0]["bushings"], cases[1]["bushings"]):
        if not np.allclose(a["center_xz_m"], b["center_xz_m"], rtol=0, atol=1e-7):
            raise ValueError("Bushing center changed")
    return dict(schema="daedalus.complex_workcell_bore_resolution.v1", pin_diameter_mm=19.96,
                cases=cases, scope="Source mesh mid-plane section, fixed centered rigid pin. "
                "No full-depth, tilt, compliance, or service result is assessed.")


if __name__ == "__main__":
    print(json.dumps(audit(), sort_keys=True, separators=(",", ":"), allow_nan=False))
