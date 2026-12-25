"""Compare sampled visibility of a guarded indexer witness in two local views."""
import argparse
import io
import json
import struct
from pathlib import Path

import numpy as np
import trimesh

from scripts.audit_workcell_pin_image_samples import camera_rays
from scripts.check_complex_workcell_motion_visibility import first_hit
from scripts.prepare_animated_slide import parse
from scripts.web_indexer_fixture import DRIVE, WITNESS, TIMES, digest, fixture, freeze, poses
from scripts.web_indexer_guard_clearance import GUARD, guard_bounds

VIEWS = {"guard_side": [1.445, .765, -.52], "opposite": [1.445, .765, -.20]}


def states(blob):
    rotations, _ = poses(blob)
    guard_bounds(blob)
    doc, _ = parse(blob)
    nodes = doc["nodes"]
    drive, = [n for n in nodes if n.get("name") == DRIVE]
    pivot = np.asarray(drive["translation"], float)
    scene = trimesh.load_scene(io.BytesIO(blob), file_type="glb", process=False)
    def world(name):
        frame, geom = scene.graph[name]
        return scene.geometry[geom].copy().apply_transform(frame)
    platform, witness, guard = (world(n) for n in (DRIVE, WITNESS, GUARD))
    out = []
    for rotation in rotations:
        transform = np.eye(4)
        transform[:3, :3] = rotation.as_matrix()
        transform[:3, 3] = pivot - rotation.apply(pivot)
        target = witness.copy().apply_transform(transform)
        blockers = np.concatenate((platform.copy().apply_transform(transform).triangles, guard.triangles))
        out.append((target, blockers))
    return out


def classify(target, blockers, eye, ray, in_frame):
    if not in_frame:
        return "outside_frame"
    hit = first_hit(target.triangles, eye, ray)
    if not np.isfinite(hit):
        return "target_miss"
    return "occluded" if first_hit(blockers, eye, ray) < hit-1e-7 else "visible"


def compare(candidate, source=None):
    source = fixture(guarded=True) if source is None else source
    result = dict(schema="daedalus.web_indexer_camera.v1", source_sha256=digest(source),
                  supplied_sha256=digest(candidate), views=VIEWS,
                  scope="Fixed source-projected rays at five poses. Only the witness, platform and "
                        "guard participate. No full-scene rendering or service result.")
    try:
        a, b = states(source), states(candidate)
        rows = []
        for t, (ref, fixed), (got, other) in zip(TIMES, a, b, strict=True):
            for view, origin in VIEWS.items():
                eye = np.asarray(origin)
                counts = {}
                for _, ray, in_frame in camera_rays(ref.vertices, eye, target=[1.42, .75, -.36]):
                    before = classify(ref, fixed, eye, ray, in_frame)
                    after = classify(got, other, eye, ray, in_frame)
                    key = before + "_to_" + after
                    counts[key] = counts.get(key, 0)+1
                rows.append(dict(time=t, view=view, transitions=counts))
        result.update(status="measured", samples=rows)
    except (ValueError, KeyError, IndexError, TypeError, struct.error) as exc:
        result.update(status="unresolved", reason=str(exc))
    return result


def controls():
    from scripts.web_indexer_guard_clearance import moved_guard
    source = fixture(guarded=True)
    return dict(schema="daedalus.web_indexer_camera_controls.v1", identity=compare(source, source),
                shifted_guard=compare(moved_guard(source), source), frozen=compare(freeze(source), source))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("candidate", type=Path, nargs="?")
    args = p.parse_args()
    print(json.dumps(compare(args.candidate.read_bytes()) if args.candidate else controls(),
                     indent=2, allow_nan=False))
