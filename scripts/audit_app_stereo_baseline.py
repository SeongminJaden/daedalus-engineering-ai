"""Measure synthetic stereo depth sensitivity to a fixed pixel perturbation."""
import json

import numpy as np

from scripts.audit_app_camera_calibration import camera, digest, project, triangulate


def audit():
    points = [[x, y, z] for x in (-.04, .04) for y in (-.03, .03) for z in (0., .025)]
    baselines, offsets = (.05, .25, .5), (0., .5, -.5)
    rows = []
    for baseline in baselines:
        cams = [camera((x, -.6, .5), (0., 0., .01)) for x in (-baseline/2, baseline/2)]
        clean = [np.array([project(c, p) for c in cams]) for p in points]
        for offset in offsets:
            errors = []
            for p, pixels in zip(points, clean, strict=True):
                changed = pixels.copy()
                changed[1, 0] += offset
                errors.append(float(np.linalg.norm(triangulate(cams, changed)-p)*1000))
            rows.append(dict(baseline_m=baseline, second_view_x_offset_px=offset,
                             max_error_mm=max(errors), rms_error_mm=float(np.sqrt(np.mean(np.square(errors))))))
    return dict(schema="daedalus.app_stereo_baseline.v1", source_sha256=digest(dict(points_m=points, baselines_m=baselines,
                                            offsets_px=offsets, look_at_m=[0., 0., .01])),
                point_count=len(points), rows=rows,
                scope="Synthetic pinhole cameras with a deterministic horizontal pixel offset. "
                      "No real capture, camera calibration or APP execution is assessed.")


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, allow_nan=False))
