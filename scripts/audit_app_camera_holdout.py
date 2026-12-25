"""Test synthetic camera calibration with a held-out view and metric ground truth."""
import json

import numpy as np

from scripts.audit_app_camera_calibration import camera, digest, project, shift_world_frame, triangulate


def audit():
    points = [[x, y, z] for x in (-.06, 0., .06) for y in (-.04, .04) for z in (0., .025)]
    cams = [camera(c, [0., 0., .01]) for c in ((-.25, -.6, .5), (.25, -.6, .5), (0., -.7, .4))]
    pixels = [[project(c, p).tolist() for c in cams] for p in points]
    shifted = shift_world_frame(cams, [.01, 0., 0.])
    cases = dict(identity=cams, one_view_shift=[shifted[0], *cams[1:]], shared_shift=shifted)
    results = {}
    for name, calibration in cases.items():
        metric, heldout = [], []
        for p, uv in zip(points, pixels, strict=True):
            rebuilt = triangulate(calibration[:2], uv[:2])
            metric.append(float(np.linalg.norm(rebuilt-p)*1000))
            heldout.append(float(np.linalg.norm(project(calibration[2], rebuilt)-uv[2])))
        results[name] = dict(max_position_error_mm=max(metric), max_heldout_error_px=max(heldout))
    return dict(schema="daedalus.app_camera_holdout.v1",
                source_sha256=digest(dict(points_m=points, cameras=cams, pixels=pixels)),
                calibration_sha256={name: digest(c) for name, c in cases.items()},
                point_count=len(points), fitting_views=[0, 1], heldout_view=2, results=results,
                scope="Synthetic pinhole controls only. A common frame shift remains invisible to "
                      "held-out reprojection without an independent metric reference. No APP run.")


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, allow_nan=False))
