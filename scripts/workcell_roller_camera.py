"""Check nine overhead depth rays per driven roller against a known pivot fault."""
from hashlib import sha256
import json

import numpy as np

from scripts import workcell_roller_pivot as pivot
from scripts.workcell_label_transfer import sample, sites

ROOT = pivot.ROOT
PARENT = "c4d2e17cfc2523de56b14b93351eb38f321ae5cb0910af3cd528514e06e5c526"


def observe(data, points, axes, angle, wrong=False, *, queries=None):
    scene = pivot.load(data)
    for (name, _, _), axis in zip(points, axes, strict=True):
        tf, key = scene.graph[name]
        offset = tf[:2, 3]
        center = axis if wrong else axis - offset
        motion = np.eye(4)
        motion[:2, :2] = pivot.turn(np.eye(2), np.zeros(2), angle).T
        motion[:2, 3] = center - motion[:2, :2] @ center
        scene.graph.update(frame_to=name, matrix=tf @ motion, geometry=key)
    return sample(scene, points=points if queries is None else queries)


def inputs():
    raw = (ROOT / "workcell-roller-pivot-v1.json").read_bytes()
    if sha256(raw).hexdigest() != PARENT:
        raise ValueError("Changed pivot baseline")
    parent = json.loads(raw)
    manifest = (ROOT / "workcell-reuse-001.json").read_bytes()
    if sha256(manifest).hexdigest() != parent["parent_sha256"]:
        raise ValueError("Changed scene manifest")
    flat = (ROOT / "complex-workcell-001.glb").read_bytes()
    shared = (ROOT / "workcell-reuse-001.glb").read_bytes()
    labels = json.loads(manifest)
    if sha256(flat).hexdigest() != labels["source_sha256"] or sha256(shared).hexdigest() != labels["sha256"]:
        raise ValueError("Changed scene input")
    points = [p for p in sites() if p[0].startswith("roller-")]
    scene = pivot.load(flat)
    axes = [np.mean([scene.geometry[f"pin-{i:02d}-{j}"].bounds.mean(axis=0)[:2]
                     for j in (0, 1)], axis=0) for i in range(len(points))]
    return parent, flat, shared, points, axes


def study():
    parent, flat, shared, points, axes = inputs()
    rows = []
    for angle in (.05, 1.):
        ref, owners = observe(flat, points, axes, angle)
        if not np.all(owners == np.array([p[0] for p in points])[:, None]):
            raise ValueError("Unexpected flat reference")
        for wrong in (False, True):
            depth, hits = observe(shared, points, axes, angle, wrong)
            if not np.isfinite(depth).all() or not np.isfinite(ref).all():
                raise ValueError("Missing depth")
            delta = np.max(abs(depth - ref), axis=1) * 1000
            changed = np.any(hits != owners, axis=1)
            truth = [r for r in parent["cases"] if r["degrees"] == angle]
            for i, case in enumerate(truth):
                if points[i][0] != f"roller-{case['roller']:02d}":
                    raise ValueError("Unexpected roller order")
                error = case["wrong_axis_error_mm" if wrong else "correct_axis_error_mm"]
                rows.append(dict(degrees=angle, wrong_pivot=wrong, roller=i,
                                 misaligned=error > parent["limit_mm"], owner_change=bool(changed[i]),
                                 peak_depth_mm=float(delta[i]), flagged=bool(changed[i] or delta[i] > .5)))
    return dict(schema="daedalus.roller_camera.v1", parent_sha256=PARENT, cases=rows,
                scope="Offline overhead nine-ray patches at nominal roller centers. Flag any owner "
                "change or depth difference over 0.5 mm relative to correctly driven flat geometry. "
                "Compare with 0.1 mm axis error. Synthetic pivot fault only, no camera noise.")


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, allow_nan=False))
