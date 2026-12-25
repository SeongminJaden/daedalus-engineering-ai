"""Measure screen-induced visibility changes across fixed synthetic camera placements."""
import hashlib
import json

import numpy as np

from scripts.audit_web_visibility_return import at_time, classify, geometry
from scripts.audit_workcell_pin_image_samples import VIEWS, camera_rays
from scripts.prepare_web_occlusion_workcell import TARGET, TIME, prepare

OFFSETS_X_M = (-.2, -.1, 0., .1, .2)


def audit():
    source, omission = prepare()
    ref, control = at_time(geometry(source), TIME), at_time(geometry(omission), TIME)
    vertices = ref[1][TARGET][0]
    rows = []
    for offset in OFFSETS_X_M:
        eye = np.array(VIEWS["elevated"], dtype=float) + [offset, 0., 0.]
        transitions = {}
        for _, ray, in_frame in camera_rays(vertices, eye):
            a = classify(ref, TARGET, eye, ray) if in_frame else "outside_frame"
            b = classify(control, TARGET, eye, ray) if in_frame else "outside_frame"
            key = a + "_to_" + b
            transitions[key] = transitions.get(key, 0) + 1
        rows.append(dict(offset_x_m=offset, eye_m=eye.tolist(), transitions=transitions))
    return dict(schema="daedalus.web_camera_placement.v1", source_sha256=hashlib.sha256(source).hexdigest(),
                omission_sha256=hashlib.sha256(omission).hexdigest(), time_s=TIME, target=TARGET, rows=rows,
                scope="Five fixed elevated-camera X offsets and 25 source-projected rays per view. "
                      "A synthetic visibility sensitivity screen, not rendered detection or mounting feasibility.")


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, allow_nan=False))
