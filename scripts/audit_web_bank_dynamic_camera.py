"""Compare bushing camera rays while the registered workcell pins move."""
import json

import numpy as np

from scripts import audit_web_bushing_bank_camera as bank_camera
from scripts import audit_web_bushing_camera as camera
from scripts import plan_web_bushing_bank as bank
from scripts.audit_complex_workcell_motion_return import tracks
from scripts.bound_web_workcell_static_sweep import rigid_scene
from scripts.prepare_animated_slide import parse
from scripts.prepare_complex_workcell_motion import TRACKS

TIMES = (0., .125, .25, .375, .5, .625, .75, .875, 1.)


def moving_parts(blob):
    rigid_scene(blob)
    doc, _ = parse(blob)
    motion = tracks(blob)
    scene = bank_camera.geometry(blob)
    pins = {}
    for name in TRACKS:
        node, = [n for n in doc["nodes"] if n.get("name") == name]
        if not np.allclose(node.get("translation", [0, 0, 0]), 0, atol=1e-12):
            raise ValueError("Expected identity pin translation at rest")
        if motion[name] is None:
            raise ValueError("Unresolved motion")
        v, f = scene["parts"][name]
        pins[name] = (v[f], motion[name])
    return scene, pins


def blockers(scene, pins, name, eye, vertices, time):
    low = np.minimum(eye, vertices.min(axis=0))
    high = np.maximum(eye, vertices.max(axis=0))
    pin_ids = [scene["ids"][n] for n in pins]
    mask = ((scene["high"] >= low).all(axis=1) & (scene["low"] <= high).all(axis=1)
            & (scene["owners"] != scene["ids"][name]) & ~np.isin(scene["owners"], pin_ids))
    parts = [scene["triangles"][mask]]
    for triangles, (_, times, xyz) in pins.values():
        offset = np.array([np.interp(time, times, xyz[:, i]) for i in range(3)])
        moved = triangles+offset
        mask = (moved.max(axis=1) >= low).all(axis=1) & (moved.min(axis=1) <= high).all(axis=1)
        parts.append(moved[mask])
    return np.concatenate(parts)


def compare(source, candidate, names):
    a, pa = moving_parts(source)
    b, pb = moving_parts(candidate)
    rows = []
    for name in names:
        va, fa = a["parts"][name]
        vb, fb = b["parts"][name]
        center = (va.min(axis=0)+va.max(axis=0))/2
        target_a, target_b = va[fa], vb[fb]
        for view, offset in camera.VIEWS.items():
            eye = center+offset
            rays = list(camera.rays(va, eye, center))
            for t in TIMES:
                ba = blockers(a, pa, name, eye, va, t)
                bb = blockers(b, pb, name, eye, vb, t)
                transitions, depths = {}, []
                for ray, framed in rays:
                    s0, d0 = camera.classify(target_a, ba, eye, ray, framed)
                    s1, d1 = camera.classify(target_b, bb, eye, ray, framed)
                    key = s0+"_to_"+s1
                    transitions[key] = transitions.get(key, 0)+1
                    if d0 is not None and d1 is not None:
                        depths.append(abs(d0-d1)*1000)
                rows.append(dict(node=name, view=view, time_s=t, transitions=transitions,
                                 max_paired_visible_depth_error_mm=max(depths) if depths else None))
    return rows


def audit():
    source, manifest = bank.choose.export.candidate()
    candidate = bank.build(source, 12)
    rows = compare(source, candidate, bank.NAMES[:12])
    lost = sum(n for row in rows for k, n in row["transitions"].items()
               if k.startswith("visible_to_") and k != "visible_to_visible")
    return dict(schema="daedalus.web_bank_dynamic_camera.v1", source_sha256=manifest["glb_sha256"],
                candidate_sha256=bank.choose.export.spacing.digest(candidate), times_s=list(TIMES),
                grid=camera.GRID, lost_visible_rays=lost, rows=rows,
                scope="Opaque source-projected rays to the modified bushings with two moving pins. "
                      "Nine sampled times do not certify continuous visibility or WEB behavior.")


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, allow_nan=False))
