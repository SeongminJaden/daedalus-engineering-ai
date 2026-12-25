"""Estimate projected pin motion at fixed field of view and image resolutions."""
import hashlib
import json

import numpy as np

from scripts.audit_web_visibility_return import at_time, geometry
from scripts.audit_workcell_pin_image_samples import VIEWS
from scripts.prepare_complex_workcell_motion import TRACKS, build
from scripts.project_complex_workcell_motion import project

RESOLUTIONS = ((640, 360), (1280, 720), (1920, 1080))


def audit():
    source, _ = build()
    scene = geometry(source)
    initial = at_time(scene, 0.)[1]
    rows = []
    for time in (.25, .5):
        state = at_time(scene, time)[1]
        for name in TRACKS:
            vertices = state[name][0]
            center = (vertices.min(axis=0) + vertices.max(axis=0)) / 2
            start = (initial[name][0].min(axis=0) + initial[name][0].max(axis=0)) / 2
            for view in ("original", "elevated"):
                for width, height in RESOLUTIONS:
                    pixels, depth = project([center, center+[0, .001, 0], start], VIEWS[view],
                                            [.025, .78, 0], [0, 1, 0], width, height, 50)
                    rows.append(dict(time_s=time, node=name, view=view, width=width, height=height,
                                     depth_m=float(depth[0]),
                                     one_mm_y_shift_px=float(np.linalg.norm(pixels[1]-pixels[0])),
                                     held_at_start_error_px=float(np.linalg.norm(pixels[2]-pixels[0]))))
    return dict(schema="daedalus.web_pin_pixel_scale.v1", source_sha256=hashlib.sha256(source).hexdigest(),
                rows=rows, scope="Pinhole projections of pin bounding-box centers at 50° vertical FOV. "
                "A 1 mm Y displacement is an illustrative local sensitivity. Pixel displacement "
                "does not establish visibility, detectability, rendering or service performance.")


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, allow_nan=False))
