"""Extend the bank containment screen to all named static scene meshes."""
import hashlib
import io
import json

import numpy as np
import trimesh

from scripts import audit_web_bank_containment as prior
from scripts import plan_web_bushing_bank as bank
from scripts.audit_web_visibility_return import at_time, geometry
from scripts.bound_web_workcell_static_sweep import rigid_scene


def bounds(triangles):
    points = np.asarray(triangles).reshape(-1, 3)
    if not len(points) or not np.isfinite(points).all():
        raise ValueError("Invalid surface")
    return np.array([points.min(axis=0), points.max(axis=0)])


def overlaps(a, b):
    return bool(np.all(a[0] <= b[1]+1e-9) and np.all(b[0] <= a[1]+1e-9))


def classify_pairs(pin_triangles, static_triangles):
    pin_bounds = {n: bounds(t) for n, t in pin_triangles.items()}
    pin_solids = {n: prior.solid(t) for n, t in pin_triangles.items()}
    rows = []
    for name, triangles in static_triangles.items():
        box = bounds(triangles)
        near = [n for n in pin_bounds if overlaps(pin_bounds[n], box)]
        shape = prior.solid(triangles) if near else None
        for pin in pin_bounds:
            status = prior.containment(pin_solids[pin], shape) if pin in near else "aabb_disjoint"
            rows.append(dict(pin=pin, static=name, status=status))
    return rows, pin_solids, pin_bounds


def audit():
    source, manifest = bank.choose.export.candidate()
    blob = bank.build(source, 12)
    rigid_scene(blob)
    checks = bank.local_checks(hashlib.sha256(blob).hexdigest(), manifest["glb_sha256"])
    if checks["minimum_swept_lower_bound_mm"] <= 0 or checks["pin_pair_lower_bound_mm"] <= 0:
        raise ValueError("Positive swept surface bounds required")
    scene = trimesh.load_scene(io.BytesIO(blob), file_type="glb", process=False)
    _, pins = at_time(geometry(blob), 0.)
    static = {}
    for name in sorted(scene.graph.nodes_geometry):
        if name in pins:
            continue
        transform, geom = scene.graph[name]
        static[name] = scene.geometry[geom].copy().apply_transform(transform).triangles
    pin_triangles = {name: row[1] for name, row in sorted(pins.items())}
    rows, shapes, boxes = classify_pairs(pin_triangles, static)
    a, b = sorted(pins)
    pair = (prior.containment(shapes[a], shapes[b]) if overlaps(boxes[a], boxes[b])
            else "aabb_disjoint")
    counts = {s:sum(r["status"] == s for r in rows)
              for s in ("aabb_disjoint", "clear", "contained", "unresolved")}
    return dict(schema="daedalus.web_bank_scene_containment.v1", source_sha256=manifest["glb_sha256"],
                candidate_sha256=hashlib.sha256(blob).hexdigest(), surface_checks=checks,
                static_nodes=len(static), counts=counts, pin_pair_initial=pair, pairs=rows,
                scope="Initial pin versus static mesh and pin-pair containment. AABB-disjoint pairs "
                      "need no solid test. Overlapping bounds require closed consistent surfaces and "
                      "unambiguous ray parity. Positive sweep bounds exclude later surface crossings. "
                      "Self-intersection, contacts and other moving objects remain unassessed.")


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, allow_nan=False))
