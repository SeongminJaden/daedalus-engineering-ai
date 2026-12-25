"""Calibrate a synthetic multi-view APP inspection control without a service run."""
import argparse
import hashlib
import json

import numpy as np


def digest(value):
    raw = json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    return hashlib.sha256(raw).hexdigest()


def camera(center, look_at):
    center, target = np.asarray(center, float), np.asarray(look_at, float)
    forward = target-center
    if np.linalg.norm(forward) < 1e-9:
        raise ValueError("Camera direction is undefined")
    forward /= np.linalg.norm(forward)
    right = np.cross(forward, [0., 0., 1.])
    if np.linalg.norm(right) < 1e-9:
        raise ValueError("Camera up direction is undefined")
    right /= np.linalg.norm(right)
    down = np.cross(forward, right)
    rotation = np.stack((right, down, forward))
    intrinsic = np.array([[800., 0., 640.], [0., 800., 360.], [0., 0., 1.]])
    return dict(K=intrinsic.tolist(), R=rotation.tolist(), t=(-rotation @ center).tolist())


def projection(cam):
    k, r, t = (np.asarray(cam[name], float) for name in ("K", "R", "t"))
    if (k.shape != (3, 3) or r.shape != (3, 3) or t.shape != (3,)
            or not all(np.isfinite(x).all() for x in (k, r, t))
            or not np.allclose(r @ r.T, np.eye(3), atol=1e-9, rtol=0)
            or not np.isclose(np.linalg.det(r), 1., atol=1e-9, rtol=0)
            or k[0, 0] <= 0 or k[1, 1] <= 0 or not np.allclose(k[2], [0, 0, 1])):
        raise ValueError("Invalid calibrated pinhole camera")
    return k @ np.column_stack((r, t))


def project(cam, point):
    p = projection(cam) @ np.r_[point, 1.]
    if p[2] <= 0:
        raise ValueError("Point is behind camera")
    return p[:2] / p[2]


def triangulate(cameras, pixels):
    if len(cameras) != len(pixels) or len(cameras) < 2:
        raise ValueError("At least two matched views required")
    equations = []
    matrices = [projection(c) for c in cameras]
    for p, uv in zip(matrices, pixels, strict=True):
        uv = np.asarray(uv, float)
        if uv.shape != (2,) or not np.isfinite(uv).all():
            raise ValueError("Invalid pixel")
        equations.extend((uv[0]*p[2]-p[0], uv[1]*p[2]-p[1]))
    _, singular, vh = np.linalg.svd(equations)
    if singular[-2] < 1e-9 or abs(vh[-1, 3]) < 1e-9:
        raise ValueError("Degenerate triangulation")
    point = vh[-1, :3] / vh[-1, 3]
    for cam in cameras:
        project(cam, point)  # Check positive depth in every view.
    return point


def shift_world_frame(cameras, offset):
    offset = np.asarray(offset, float)
    return [dict(c, t=(np.asarray(c["t"])-np.asarray(c["R"]) @ offset).tolist()) for c in cameras]


def audit():
    points = [[x, y, z] for x in (-.06, 0., .06) for y in (-.04, .04) for z in (0., .025)]
    cams = [camera(c, [0., 0., .01]) for c in ((-.25, -.6, .5), (.25, -.6, .5), (0., -.7, .4))]
    observations = [[project(c, p).tolist() for c in cams] for p in points]
    shifted = shift_world_frame(cams, [.01, 0., 0.])
    results = {}
    for name, calibration in (("identity", cams), ("world_shift_10mm", shifted)):
        errors, reprojection = [], []
        for p, uv in zip(points, observations, strict=True):
            rebuilt = triangulate(calibration, uv)
            errors.append(float(np.linalg.norm(rebuilt-p)*1000))
            reprojection.extend(float(np.linalg.norm(project(c, rebuilt)-pixel))
                                for c, pixel in zip(calibration, uv, strict=True))
        results[name] = dict(max_position_error_mm=max(errors), max_reprojection_error_px=max(reprojection))
    source = dict(points_m=points, cameras=cams, pixels=observations)
    return dict(schema="daedalus.app_camera_calibration_control.v1", source_sha256=digest(source),
                shifted_cameras_sha256=digest(shifted), point_count=len(points), camera_count=len(cams),
                results=results, scope="Synthetic pinhole triangulation with known world coordinates. "
                "A shared frame shift can preserve reprojection while corrupting metric position. "
                "This is not an AeroPyle result or a verified camera-file import format.")


if __name__ == "__main__":
    argparse.ArgumentParser(description=__doc__).parse_args()
    print(json.dumps(audit(), indent=2, allow_nan=False))
