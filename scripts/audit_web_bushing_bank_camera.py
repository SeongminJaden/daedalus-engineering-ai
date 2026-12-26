"""Check static camera visibility across every selected workcell bushing."""
import json

import numpy as np

from scripts import audit_web_bushing_camera as camera
from scripts import plan_web_bushing_bank as bank
from scripts.audit_web_scene_raster import scene_parts


def geometry(blob):
    parts = scene_parts(blob)
    triangles, owners = [], []
    ids = {}
    for i, (name, (vertices, faces)) in enumerate(parts.items()):
        ids[name] = i
        triangles.append(vertices[faces])
        owners.append(np.full(len(faces), i, dtype=np.int32))
    triangles = np.concatenate(triangles)
    return dict(parts=parts, ids=ids, triangles=triangles, owners=np.concatenate(owners),
                low=triangles.min(axis=1), high=triangles.max(axis=1))


def local(scene, name, eye, target_vertices):
    vertices, faces = scene["parts"][name]
    lo = np.minimum(eye, target_vertices.min(axis=0))
    hi = np.maximum(eye, target_vertices.max(axis=0))
    mask = ((scene["high"] >= lo).all(axis=1) & (scene["low"] <= hi).all(axis=1)
            & (scene["owners"] != scene["ids"][name]))
    return vertices[faces], scene["triangles"][mask]


def compare(source, candidate, names):
    a, b = geometry(source), geometry(candidate)
    rows = []
    for name in names:
        if name not in a["parts"] or name not in b["parts"]:
            raise ValueError("Missing registered bushing")
        vertices = a["parts"][name][0]
        center = (vertices.min(axis=0)+vertices.max(axis=0))/2
        for view, offset in camera.VIEWS.items():
            eye = center+offset
            target_a, blockers_a = local(a, name, eye, vertices)
            target_b, blockers_b = local(b, name, eye, b["parts"][name][0])
            transitions, errors = {}, []
            for ray, framed in camera.rays(vertices, eye, center):
                before, d0 = camera.classify(target_a, blockers_a, eye, ray, framed)
                after, d1 = camera.classify(target_b, blockers_b, eye, ray, framed)
                key = before+"_to_"+after
                transitions[key] = transitions.get(key, 0)+1
                if d0 is not None and d1 is not None:
                    errors.append(abs(d0-d1)*1000)
            rows.append(dict(node=name, view=view, transitions=transitions,
                             max_paired_visible_depth_error_mm=max(errors) if errors else None))
    return rows


def audit():
    source, manifest = bank.choose.export.candidate()
    count = 12
    candidate = bank.build(source, count)
    return dict(schema="daedalus.web_bushing_bank_camera.v1",
                source_sha256=manifest["glb_sha256"],
                candidate_sha256=bank.choose.export.spacing.digest(candidate),
                grid=camera.GRID, rows=compare(source, candidate, bank.NAMES[:count]),
                scope="Static source-projected rays for the twelve modified bushings. "
                      "No animated visibility, shading, detector or WEB result is measured.")


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, allow_nan=False))
