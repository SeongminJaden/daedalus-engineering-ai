"""Screen initial solid containment for registered pins and bushings."""
import hashlib
import io
import json

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
import trimesh

from scripts import plan_web_bushing_bank as bank
from scripts.audit_web_visibility_return import at_time, geometry
from scripts.audit_workcell_topology import WELD_M
from scripts.bound_web_workcell_static_sweep import rigid_scene

DIRECTIONS = ((1., .371, .217), (.193, 1., .417), (.319, .271, 1.))


def solid(triangles):
    triangles = np.asarray(triangles, float)
    if triangles.ndim != 3 or triangles.shape[1:] != (3, 3) or not np.isfinite(triangles).all():
        raise ValueError("Invalid triangles")
    vertices, first, inverse = np.unique(np.rint(triangles.reshape(-1, 3)/WELD_M).astype(np.int64),
                                        axis=0, return_index=True, return_inverse=True)
    mesh = trimesh.Trimesh(vertices=triangles.reshape(-1, 3)[first], faces=inverse.reshape(-1, 3), process=False)
    if not len(vertices) or not mesh.is_watertight or not mesh.is_winding_consistent or abs(mesh.volume) < 1e-15:
        return None
    edges = mesh.edges_unique
    graph = coo_matrix((np.ones(len(edges)), (edges[:, 0], edges[:, 1])),
                       shape=(len(vertices), len(vertices))).tocsr()
    count, labels = connected_components(graph, directed=False)
    representatives = [mesh.vertices[np.flatnonzero(labels == i)[0]] for i in range(count)]
    return mesh, representatives


def inside(point, mesh):
    point = np.asarray(point)
    if np.any(point < mesh.bounds[0]-1e-9) or np.any(point > mesh.bounds[1]+1e-9):
        return False
    a, b, c = np.moveaxis(mesh.triangles, 1, 0)
    e1, e2 = b-a, c-a
    votes = []
    for direction in DIRECTIONS:
        d = np.asarray(direction)
        d = d/np.linalg.norm(d)
        h = np.cross(d, e2)
        determinant = np.einsum("ij,ij->i", e1, h)
        valid = np.abs(determinant) > 1e-16
        inv = np.zeros_like(determinant)
        inv[valid] = 1/determinant[valid]
        s = point-a
        u = inv*np.einsum("ij,ij->i", s, h)
        q = np.cross(s, e1)
        v = inv*(q @ d)
        t = inv*np.einsum("ij,ij->i", e2, q)
        hit = valid & (u >= -1e-9) & (v >= -1e-9) & (u+v <= 1+1e-9) & (t >= -1e-9)
        if np.any(hit & ((np.abs(u) < 1e-9) | (np.abs(v) < 1e-9)
                         | (np.abs(1-u-v) < 1e-9) | (np.abs(t) < 1e-9))):
            continue
        votes.append(bool(np.count_nonzero(hit) % 2))
    return votes[0] if len(votes) >= 2 and len(set(votes)) == 1 else None


def containment(a, b):
    if a is None or b is None:
        return "unresolved"
    results = [inside(p, b[0]) for p in a[1]] + [inside(p, a[0]) for p in b[1]]
    if any(r is True for r in results):
        return "contained"
    return "unresolved" if any(r is None for r in results) else "clear"


def audit():
    source, manifest = bank.choose.export.candidate()
    blob = bank.build(source, 12)
    rigid_scene(blob)
    static_report = bank.local_checks(hashlib.sha256(blob).hexdigest(), manifest["glb_sha256"])
    if static_report["minimum_swept_lower_bound_mm"] <= 0 or static_report["pin_pair_lower_bound_mm"] <= 0:
        raise ValueError("Positive surface separation required for initial containment inference")
    scene = trimesh.load_scene(io.BytesIO(blob), file_type="glb", process=False)
    _, pins = at_time(geometry(blob), 0.)
    pin_solids = {name: solid(triangles) for name, (_, triangles) in pins.items()}
    rows = []
    for name in bank.NAMES:
        transform, geom = scene.graph[name]
        mesh = scene.geometry[geom].copy().apply_transform(transform)
        bushing = solid(mesh.triangles)
        for pin, shape in sorted(pin_solids.items()):
            rows.append(dict(pin=pin, bushing=name, status=containment(shape, bushing)))
    return dict(schema="daedalus.web_bank_containment.v1", source_sha256=manifest["glb_sha256"],
                candidate_sha256=hashlib.sha256(blob).hexdigest(), local_surface_checks=static_report,
                pairs=rows, clear=sum(r["status"] == "clear" for r in rows),
                contained=sum(r["status"] == "contained" for r in rows),
                unresolved=sum(r["status"] == "unresolved" for r in rows),
                scope="Initial pin-to-bushing containment on welded closed surfaces. Positive swept surface "
                      "bounds exclude later crossings for these pairs. Other solids, self-intersection, "
                      "contact and service results remain unassessed.")


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, allow_nan=False))
