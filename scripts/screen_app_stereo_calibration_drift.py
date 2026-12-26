"""Screen stereo pose bias from a displaced or rotated right camera."""
import json

import numpy as np
from scipy.spatial.transform import Rotation

from scripts import screen_app_stereo_time_skew as timing

DRIFTS = {"baseline_x_mm": (-2., -1., -.5, 0., .5, 1., 2.),
          "world_yaw_deg": (-.2, -.1, -.05, 0., .05, .1, .2)}


def displaced_camera(cam, kind, amount):
    if not np.isfinite(amount):
        raise ValueError("Nonfinite camera drift")
    r, t = np.asarray(cam["R"]), np.asarray(cam["t"])
    eye = -r.T @ t
    if kind == "baseline_x_mm":
        eye = eye + np.array([amount/1000, 0., 0.])
    elif kind == "world_yaw_deg":
        turn = Rotation.from_rotvec([0., 0., np.deg2rad(amount)]).as_matrix()
        r = r @ turn.T
    else:
        raise ValueError("Unknown camera drift")
    return dict(cam, R=r.tolist(), t=(-r @ eye).tolist())


def evaluate(blob, nominal, kind, amount):
    vis = timing.visibility
    actual = [nominal[0], displaced_camera(nominal[1], kind, amount), nominal[2]]
    blockers, workpiece = vis.geometry(blob)
    eyes = [-np.asarray(c["R"]).T @ np.asarray(c["t"]) for c in actual]
    points, pixels = [], []
    for target in vis.targets():
        if target["face"] != "top":
            continue
        point = np.asarray(target["point"])
        if not all(vis.classify(point, eye, blockers, workpiece) == "visible" for eye in eyes):
            continue
        points.append(point)
        pixels.append([timing.stereo.camera.project(c, point) for c in actual])
    if len(points) < 3:
        return dict(status="unresolved", landmarks=len(points))
    def fit(calibration):
        observed = [timing.stereo.camera.triangulate(calibration[:2], uv[:2]) for uv in pixels]
        rotation, translation = timing.pose.rigid_fit(points, observed)
        center = rotation @ vis.CENTER + translation
        angle = np.degrees(np.arccos(np.clip((np.trace(rotation)-1)/2, -1, 1)))
        heldout = max(np.linalg.norm(timing.stereo.camera.project(nominal[2], rotation @ p+translation)-uv[2])
                      for p, uv in zip(points, pixels, strict=True))
        return dict(center_mm=float(np.linalg.norm(center-vis.CENTER)*1000),
                    rotation_deg=float(angle), heldout_px=float(heldout))
    try:
        return dict(status="measured", landmarks=len(points), nominal_calibration=fit(nominal),
                    exact_calibration_oracle=fit(actual))
    except ValueError as exc:
        return dict(status="unresolved", landmarks=len(points), reason=str(exc))


def audit():
    blob = timing.visibility.gripper.reference()
    cams = timing.layout.cameras(timing.layout.LAYOUTS["front"])
    rows = []
    for kind, amounts in DRIFTS.items():
        for amount in amounts:
            result = evaluate(blob, cams, kind, amount)
            fit = result.get("nominal_calibration", {})
            passes = (result["status"] == "measured" and result["landmarks"] >= timing.layout.MIN_LANDMARKS
                      and fit["center_mm"] <= timing.stereo.POSITION_LIMIT_MM
                      and fit["rotation_deg"] <= timing.layout.ROTATION_LIMIT_DEG)
            rows.append(dict(kind=kind, drift=amount, result=result, passes=passes))
    return dict(schema="daedalus.app_stereo_calibration_drift.v1",
                position_limit_mm=timing.stereo.POSITION_LIMIT_MM,
                rotation_limit_deg=timing.layout.ROTATION_LIMIT_DEG, rows=rows,
                scope="Static synthetic scene with a displaced right camera. Observations use true "
                      "extrinsics, reconstruction uses nominal or exact extrinsics. No calibration "
                      "estimator, sensor or APP output is measured.")


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, allow_nan=False))
