"""Verify shared bushing meshes in the complete animated scene."""
import hashlib
import json

import numpy as np

from scripts import audit_web_bank_dynamic_camera as dynamic
from scripts import audit_web_bushing_camera as camera
from scripts import compact_web_animation_keys as compact
from scripts import prepare_web_textured_bank as bank
from scripts import screen_web_bushing_instances as instances

TIMES = (0., .5, 1.)


def compare(base, candidate):
    a, pa = dynamic.moving_parts(base)
    b, pb = dynamic.moving_parts(candidate)
    if a["parts"].keys() != b["parts"].keys() or pa.keys() != pb.keys():
        raise ValueError("Scene roster changed")
    geometry = []
    for name in sorted(a["parts"]):
        va, fa = a["parts"][name]
        vb, fb = b["parts"][name]
        if va.shape != vb.shape or not np.array_equal(fa, fb):
            raise ValueError("Scene topology changed")
        geometry.append(dict(node=name, max_vertex_error_m=float(np.linalg.norm(va-vb, axis=1).max())))
    for name in pa:
        if not all(np.array_equal(x, y) for x, y in zip(pa[name][1][1:], pb[name][1][1:], strict=True)):
            raise ValueError("Pin animation changed")
    rows = []
    for name in (bank.bank.NAMES[0], bank.bank.NAMES[5], bank.bank.NAMES[11]):
        va, fa = a["parts"][name]
        vb, fb = b["parts"][name]
        center = (va.min(axis=0)+va.max(axis=0))/2
        for view, offset in camera.VIEWS.items():
            eye = center+offset
            rays = list(camera.rays(va, eye, center))
            for time in TIMES:
                ba = dynamic.blockers(a, pa, name, eye, va, time)
                bb = dynamic.blockers(b, pb, name, eye, vb, time)
                transitions, depths = {}, []
                for ray, framed in rays:
                    s0, d0 = camera.classify(va[fa], ba, eye, ray, framed)
                    s1, d1 = camera.classify(vb[fb], bb, eye, ray, framed)
                    key = s0+"_to_"+s1
                    transitions[key] = transitions.get(key, 0)+1
                    if d0 is not None and d1 is not None:
                        depths.append(abs(d0-d1)*1000)
                rows.append(dict(node=name, view=view, time_s=time, transitions=transitions,
                                 max_paired_depth_error_mm=max(depths) if depths else None))
    return dict(geometry=geometry, camera_rows=rows)


def audit():
    source, manifest = bank.bank.choose.export.candidate()
    base = compact.compact(bank.build(bank.bank.build(source, 12)))
    candidate, _ = instances.instance(base)
    result = compare(base, candidate)
    return dict(schema="daedalus.web_instance_scene.v1", source_sha256=manifest["glb_sha256"],
                base_sha256=hashlib.sha256(base).hexdigest(),
                candidate_sha256=hashlib.sha256(candidate).hexdigest(), times_s=list(TIMES),
                scope="All scene nodes are checked in world coordinates at rest. Three bushings "
                      "are sampled from three views at three pin times. Sparse opaque rays do not "
                      "certify continuous visibility, shading or WEB behavior.", **result)


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, allow_nan=False))
