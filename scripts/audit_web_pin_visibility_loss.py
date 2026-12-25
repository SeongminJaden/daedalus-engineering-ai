"""Measure camera-ray consequences of one missing workcell translation."""
import json

import numpy as np

from scripts.audit_web_single_pin_channel import drop_channel
from scripts.audit_web_temporal_visibility import classify_rays
from scripts.audit_web_visibility_return import at_time, geometry
from scripts.audit_workcell_pin_image_samples import VIEWS, camera_rays
from scripts.prepare_complex_workcell_motion import TRACKS, build
from scripts.prepare_web_occlusion_workcell import digest


def transitions(expected, actual):
    counts = {}
    for before, after in zip(expected, actual, strict=True):
        key = before + "_to_" + after
        counts[key] = counts.get(key, 0) + 1
    return counts


def audit():
    source, _ = build()
    reference = at_time(geometry(source), .5)
    controls = {}
    for dropped in TRACKS:
        candidate = drop_channel(source, dropped)
        supplied = at_time(geometry(candidate), .5)
        rows = []
        for view in ("original", "elevated"):
            eye = np.asarray(VIEWS[view])
            for name in TRACKS:
                rays = list(camera_rays(reference[1][name][0], eye))
                expected = classify_rays(reference, name, eye, rays)
                actual = classify_rays(supplied, name, eye, rays)
                rows.append(dict(time_s=.5, view=view, node=name,
                                 transitions=transitions(expected, actual)))
        controls[dropped] = dict(candidate_sha256=digest(candidate), rows=rows)
    return dict(schema="daedalus.web_pin_visibility_loss.v1", source_sha256=digest(source),
                time_s=.5, controls=controls,
                scope="Local single-channel removals. Fixed source-projected 5×5 rays per "
                      "pin and camera. Transitions are source to candidate visibility, "
                      "not rendered detections or a service result.")


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, sort_keys=True, allow_nan=False))
