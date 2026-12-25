"""Measure how sparse camera grids miss a shifted workcell screen edge."""
import json

import numpy as np

from scripts.audit_web_screen_control_matrix import displaced
from scripts.audit_web_temporal_visibility import classify_rays
from scripts.audit_web_visibility_return import at_time, geometry
from scripts.audit_workcell_pin_image_samples import VIEWS, camera_rays
from scripts.prepare_web_occlusion_workcell import TARGET, TIME, digest, prepare


def audit():
    source, _ = prepare()
    shifted = displaced(source, .014)
    ref = at_time(geometry(source), TIME)
    candidate = at_time(geometry(shifted), TIME)
    eye = np.array(VIEWS["elevated"])
    rows = []
    for size in (5, 9, 17):
        rays = list(camera_rays(ref[1][TARGET][0], eye, size=size))
        expected = classify_rays(ref, TARGET, eye, rays)
        actual = classify_rays(candidate, TARGET, eye, rays)
        rows.append(dict(grid=size, rays=len(rays), source_visible=expected.count("visible"),
                         shifted_visible=actual.count("visible"), shifted_occluded=actual.count("occluded"),
                         target_misses=actual.count("target_miss"),
                         outside_frame=actual.count("outside_frame")))
    return dict(schema="daedalus.web_visibility_resolution.v1", source_sha256=digest(source),
                shifted_sha256=digest(shifted), shift_x_mm=14., time_s=TIME, view="elevated", target=TARGET,
                rows=rows, scope="Source-projected regular ray grids on opaque triangles. A 5×5 grid "
                "can miss a screen edge. Denser grids remain samples, not rendered pixel coverage.")


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, allow_nan=False))
