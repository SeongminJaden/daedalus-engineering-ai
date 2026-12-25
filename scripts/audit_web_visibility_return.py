"""Compare source-camera pin visibility with a local workcell return."""
import argparse
import hashlib
import io
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.audit_complex_workcell_motion_return import tracks
from scripts.audit_workcell_pin_image_samples import VIEWS, camera_rays, nearby
from scripts.check_complex_workcell_motion_visibility import first_hit
from scripts.prepare_animated_slide import parse
from scripts.prepare_complex_workcell_motion import TRACKS, build


def geometry(blob):
    doc, _ = parse(blob)
    motion = tracks(blob)
    names = set(TRACKS)
    for clip in doc.get("animations", []):
        for channel in clip["channels"]:
            target = channel["target"]
            node = target.get("node")
            if node is None or doc["nodes"][node].get("name") not in names or target["path"] != "translation":
                raise ValueError("Unsupported animation outside named pin translations")
    if any(v is None for v in motion.values()):
        raise ValueError("Unresolved pin transforms")
    scene = trimesh.load_scene(io.BytesIO(blob), file_type="glb", process=False)
    fixed, pins = [], {}
    for name in sorted(scene.graph.nodes_geometry):
        transform, geom = scene.graph[name]
        mesh = scene.geometry[geom].copy()
        mesh.apply_transform(transform)
        if name in names:
            # Translation in the node's static transform is replaced by animation.
            mesh.apply_translation(-transform[:3, 3])
            pins[name] = mesh
        else:
            fixed.append(mesh.triangles)
    if set(pins) != names:
        raise ValueError("Missing named pin geometry")
    static = np.concatenate(fixed) if fixed else np.empty((0, 3, 3))
    return static, pins, motion


def at_time(scene, time):
    static, pins, motion = scene
    moved = {}
    for name, mesh in pins.items():
        _, keys, xyz = motion[name]
        shift = np.array([np.interp(time, keys, xyz[:, i]) for i in range(3)])
        moved[name] = (mesh.vertices + shift, mesh.triangles + shift)
    return static, moved


def classify(scene, name, eye, ray):
    static, pins = scene
    vertices, target = pins[name]
    hit = first_hit(target, eye, ray)
    if not np.isfinite(hit):
        return "target_miss"
    others = [tri for n, (_, tri) in pins.items() if n != name]
    blockers = nearby(np.concatenate([static, *others]), eye, vertices)
    blocker = first_hit(blockers, eye, ray)
    return "occluded" if blocker < hit - 1e-7 else "visible"


def compare(candidate, views=("original", "elevated"), times=(.25, .5)):
    if not views or any(v not in VIEWS for v in views):
        raise ValueError("Unknown or empty camera views")
    if not times or any(not np.isfinite(t) or not 0 <= t <= 1 for t in times):
        raise ValueError("Expected clip times in [0, 1]")
    source, _ = build()
    baseline = geometry(source)
    try:
        supplied = geometry(candidate)
    except ValueError as exc:
        return dict(schema="daedalus.web_visibility_return.v1",
                    source_sha256=hashlib.sha256(source).hexdigest(),
                    candidate_sha256=hashlib.sha256(candidate).hexdigest(),
                    status="unresolved", reason=str(exc), rows=[])
    rows = []
    for time in times:
        ref = at_time(baseline, time)
        actual = at_time(supplied, time)
        for view in views:
            eye = np.array(VIEWS[view])
            for name in TRACKS:
                vertices = ref[1][name][0]
                transitions = {}
                for _, ray, in_frame in camera_rays(vertices, eye):
                    a = classify(ref, name, eye, ray) if in_frame else "outside_frame"
                    b = classify(actual, name, eye, ray) if in_frame else "outside_frame"
                    key = a + "_to_" + b
                    transitions[key] = transitions.get(key, 0) + 1
                rows.append(dict(time_s=time, view=view, node=name, transitions=transitions))
    return dict(schema="daedalus.web_visibility_return.v1", status="measured",
                source_sha256=hashlib.sha256(source).hexdigest(),
                candidate_sha256=hashlib.sha256(candidate).hexdigest(), rows=rows,
                scope="Fixed source-projected 5x5 rays, opaque double-sided triangles, "
                      "named linear root translations only. Sparse visibility screen, not rendered coverage.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate", type=Path)
    args = parser.parse_args()
    print(json.dumps(compare(args.candidate.read_bytes()), indent=2, allow_nan=False))
