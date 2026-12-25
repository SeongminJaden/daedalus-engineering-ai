"""Compare moving pin world bounds in one local workcell GLB."""
import argparse
import hashlib
import io
import json
from pathlib import Path

import numpy as np
import trimesh

from scripts.audit_complex_workcell_motion_return import tracks
from scripts.prepare_animated_slide import parse
from scripts.prepare_complex_workcell_motion import TRACKS, build


def pin_bounds(blob):
    doc, _ = parse(blob)
    positions = tracks(blob)
    scene = trimesh.load_scene(io.BytesIO(blob), file_type="glb", process=False)
    nodes = set(scene.graph.nodes_geometry)
    result = {}
    for name in TRACKS:
        # Rotation, scale and morph animation require a different evaluator.
        matches = [i for i, n in enumerate(doc["nodes"]) if n.get("name") == name]
        other_motion = any(c["target"].get("node") in matches and
                           c["target"].get("path") != "translation"
                           for clip in doc.get("animations", []) for c in clip["channels"])
        if name not in nodes or positions[name] is None or other_motion:
            result[name] = None
            continue
        transform, geometry = scene.graph[name]
        mesh = scene.geometry[geometry]
        # tracks() restricts targets to unparented roots with identity rotation
        # and scale. Remove the static translation before applying animation.
        if not np.allclose(transform[:3, :3], np.eye(3), atol=1e-12, rtol=0):
            result[name] = None
            continue
        bounds = np.asarray(mesh.bounds, dtype=float)
        if bounds.shape != (2, 3) or not np.isfinite(bounds).all():
            result[name] = None
            continue
        result[name] = (bounds, positions[name])
    return result


def compare(blob, tolerance_mm):
    if not np.isfinite(tolerance_mm) or tolerance_mm < 0:
        raise ValueError("Expected finite nonnegative tolerance")
    source, _ = build()
    reference, supplied = pin_bounds(source), pin_bounds(blob)
    rows = {}
    for name in TRACKS:
        ref, actual = reference[name], supplied[name]
        if ref is None:
            raise ValueError("Unresolved pinned source pin")
        if actual is None:
            rows[name] = dict(status="unresolved", max_bound_error_mm=None, worst_time_s=None)
            continue
        times = sorted({0., 1., *(float(t) for t in ref[1][1] if 0 <= t <= 1),
                        *(float(t) for t in actual[1][1] if 0 <= t <= 1)})

        def bounds_at(item):
            bounds, (_, keys, xyz) = item
            shift = np.column_stack([np.interp(times, keys, xyz[:, i]) for i in range(3)])
            return bounds[None, :, :] + shift[:, None, :]

        errors = np.linalg.norm(bounds_at(ref) - bounds_at(actual), axis=2) * 1000
        ti, corner = np.unravel_index(np.argmax(errors), errors.shape)
        worst = float(errors[ti, corner])
        rows[name] = dict(status="within_screen" if worst <= tolerance_mm else "outside_screen",
                          max_bound_error_mm=worst, worst_time_s=times[ti],
                          worst_corner="min" if corner == 0 else "max")
    return dict(schema="daedalus.web_pin_envelopes.v1",
                source_sha256=hashlib.sha256(source).hexdigest(),
                candidate_sha256=hashlib.sha256(blob).hexdigest(),
                tolerance_mm=tolerance_mm, pins=rows,
                scope="World AABB corner displacement for named root pins over linear translations, 0–1 s. "
                      "Bounds do not establish surface clearance, collision, or rendered visibility.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate", type=Path)
    parser.add_argument("--tolerance-mm", type=float, required=True)
    args = parser.parse_args()
    print(json.dumps(compare(args.candidate.read_bytes(), args.tolerance_mm), indent=2, allow_nan=False))
