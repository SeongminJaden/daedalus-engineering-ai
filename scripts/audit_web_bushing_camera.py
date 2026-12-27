"""Compare fixed camera rays on the packed workcell's registered bushing."""
import argparse
import json
from pathlib import Path

import numpy as np

from scripts import audit_web_bushing_bore as bore
from scripts import audit_web_packed_workcell as packed
from scripts import choose_web_bushing_resolution as choose
from scripts.audit_web_scene_raster import scene_parts
from scripts.audit_workcell_pin_image_samples import nearby
from scripts.check_complex_workcell_motion_visibility import first_hit
from scripts.prepare_animated_slide import encode, parse

# Offsets are in the workcell frame, relative to the source bore centre.
VIEWS = {"axial": (0., .12, 0.), "oblique": (.07, .10, .04), "reverse": (0., -.12, 0.)}
GRID = 7


def geometry(blob):
    parts = scene_parts(blob)
    if bore.NODE not in parts:
        raise ValueError("Registered bushing is missing")
    vertices, faces = parts.pop(bore.NODE)
    triangles = vertices[faces]
    others = np.concatenate([v[f] for v, f in parts.values()])
    return vertices, triangles, others


def rays(vertices, eye, center, size=GRID, phase=(.5, .5)):
    if (type(size) is not int or not 1 <= size <= 21 or len(phase) != 2
            or any(not 0 < x < 1 for x in phase)):
        raise ValueError("Expected a bounded grid and interior cell phases")
    forward = center-eye
    forward /= np.linalg.norm(forward)
    up_hint = np.array([0., 0., 1.])
    right = np.cross(forward, up_hint)
    right /= np.linalg.norm(right)
    up = np.cross(right, forward)
    delta = vertices-eye
    depth = delta @ forward
    if np.any(depth <= 0):
        raise ValueError("Target crosses camera plane")
    xy = np.column_stack((delta @ right / depth, delta @ up / depth))
    low, high = xy.min(axis=0), xy.max(axis=0)
    limit = np.tan(np.deg2rad(50)/2)
    for y in low[1]+(np.arange(size)+phase[1])*(high[1]-low[1])/size:
        for x in low[0]+(np.arange(size)+phase[0])*(high[0]-low[0])/size:
            ray = forward+x*right+y*up
            yield ray/np.linalg.norm(ray), abs(x) <= limit*1280/720 and abs(y) <= limit


def classify(target, blockers, eye, ray, framed):
    if not framed:
        return "outside_frame", None
    hit = first_hit(target, eye, ray)
    if not np.isfinite(hit):
        return "target_miss", None
    if first_hit(blockers, eye, ray) < hit-1e-7:
        return "occluded", None
    return "visible", float(hit)


def compare(blob):
    source, _ = choose.export.candidate()
    reference = geometry(source)
    supplied = geometry(blob)
    center = (reference[0].min(axis=0)+reference[0].max(axis=0))/2
    rows = []
    for view, offset in VIEWS.items():
        eye = center+offset
        a = nearby(reference[2], eye, reference[0])
        b = nearby(supplied[2], eye, supplied[0])
        transitions, errors = {}, []
        for ray, framed in rays(reference[0], eye, center):
            before, d0 = classify(reference[1], a, eye, ray, framed)
            after, d1 = classify(supplied[1], b, eye, ray, framed)
            key = before+"_to_"+after
            transitions[key] = transitions.get(key, 0)+1
            if d0 is not None and d1 is not None:
                errors.append(abs(d0-d1)*1000)
        rows.append(dict(view=view, transitions=transitions,
                         max_paired_visible_depth_error_mm=max(errors) if errors else None))
    return dict(schema="daedalus.web_bushing_camera.v1",
                source_sha256=choose.export.spacing.digest(source),
                supplied_sha256=choose.export.spacing.digest(blob), grid=GRID, rows=rows,
                scope="Source-projected sparse rays with opaque static geometry at the registered "
                      "rest pose. No shading, detector, animation or WEB result is measured.")


def shifted(blob):
    doc, binary = parse(blob)
    node, = [n for n in doc["nodes"] if n.get("name") == bore.NODE]
    if any(k in node for k in ("matrix", "translation", "rotation", "scale", "children")):
        raise ValueError("Unexpected bushing transform")
    node["translation"] = [.003, 0., 0.]
    return encode(doc, binary)


def controls():
    blob = packed.reference()
    return dict(schema="daedalus.web_bushing_camera_controls.v1",
                packed=compare(blob), shifted=compare(shifted(blob)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate", type=Path, nargs="?")
    args = parser.parse_args()
    print(json.dumps(compare(args.candidate.read_bytes()) if args.candidate else controls(),
                     indent=2, allow_nan=False))
