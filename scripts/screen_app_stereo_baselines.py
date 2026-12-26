"""Screen illustrative stereo baselines for a synthetic gripper workpiece."""
import json
from itertools import product

import numpy as np

from scripts import audit_app_camera_calibration as camera

CENTER = np.array([0., .075, 0.])
BASELINES_M = (.05, .2, .5)
PIXEL_ERROR = .5
POSITION_LIMIT_MM = 2.
POINTS = tuple(product((-.01925, .01925), (.025, .065, .105), (-.006, .006)))


def cameras(baseline):
    if not np.isfinite(baseline) or baseline <= 0:
        raise ValueError("A positive finite baseline is required")
    x, y, z = CENTER
    return [camera.camera([x-baseline/2, y-.6, z+.5], CENTER),
            camera.camera([x+baseline/2, y-.6, z+.5], CENTER),
            camera.camera([x, y-.7, z+.4], CENTER)]


def resized_cameras(baseline, resolution):
    width, height = resolution
    if (type(width) is not int or type(height) is not int or width <= 0 or height <= 0
            or width*9 != height*16):
        raise ValueError("Expected a positive 16:9 image size")
    cams = cameras(baseline)
    for cam in cams:
        k = np.asarray(cam["K"], float)
        k[0, :] *= width/1280
        k[1, :] *= height/720
        cam["K"] = k.tolist()
    return cams


def evaluate(baseline, pixel_error=PIXEL_ERROR, resolution=None):
    if not np.isfinite(pixel_error) or pixel_error < 0:
        raise ValueError("Pixel error must be finite and nonnegative")
    cams = cameras(baseline) if resolution is None else resized_cameras(baseline, resolution)
    errors, heldout = [], []
    worst = None
    for point in POINTS:
        uv = [camera.project(c, point) for c in cams]
        for signs in product((-1., 1.), repeat=4):
            offsets = np.asarray(signs).reshape(2, 2)*pixel_error
            rebuilt = camera.triangulate(cams[:2], np.asarray(uv[:2])+offsets)
            error = float(np.linalg.norm(rebuilt-point)*1000)
            check = float(np.linalg.norm(camera.project(cams[2], rebuilt)-uv[2]))
            if not errors or error > max(errors):
                worst = dict(point_m=list(point), pixel_offsets=offsets.tolist())
            errors.append(error)
            heldout.append(check)
    return dict(baseline_m=baseline, trials=len(errors), max_position_error_mm=max(errors),
                rms_position_error_mm=float(np.sqrt(np.mean(np.square(errors)))),
                max_heldout_reprojection_px=max(heldout),
                within_position_limit=sum(e <= POSITION_LIMIT_MM for e in errors),
                all_within_limit=all(e <= POSITION_LIMIT_MM for e in errors), worst=worst)


def audit():
    rows = [evaluate(b) for b in BASELINES_M]
    selected = next((r["baseline_m"] for r in rows if r["all_within_limit"]), None)
    return dict(schema="daedalus.app_stereo_baseline_screen.v1",
                input_sha256=camera.digest(dict(points=POINTS, center=CENTER.tolist(),
                                                baselines=BASELINES_M, pixel_error=PIXEL_ERROR)),
                pixel_error=PIXEL_ERROR, position_limit_mm=POSITION_LIMIT_MM,
                point_count=len(POINTS), rows=rows, smallest_passing_baseline_m=selected,
                scope="Synthetic pinhole cameras and all signed half-pixel corners at fixed standoff. "
                      "The third view is held out. No measured calibration, visibility or APP result.")


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, allow_nan=False))
