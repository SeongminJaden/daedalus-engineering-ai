"""Measure synthetic stereo pose bias from asynchronous exposures."""
import json

import numpy as np

from scripts import audit_app_stereo_gripper_visibility as visibility
from scripts import plan_app_occlusion_robust_stereo as layout
from scripts import screen_app_stereo_gripper_pose as pose
from scripts import screen_app_stereo_baselines as stereo

SKEWS_S = (-.04, -.02, -.01, -.005, 0., .005, .01, .02, .04)
VELOCITIES = {"lateral": (.2, 0., 0.), "longitudinal": (0., .2, 0.)}


def evaluate(blob, cams, velocity, skew, correction_velocity=None):
    blockers, workpiece = visibility.geometry(blob)
    velocity = np.asarray(velocity, float)
    if velocity.shape != (3,) or not np.isfinite(velocity).all() or not np.isfinite(skew):
        raise ValueError("Invalid motion")
    correction = velocity if correction_velocity is None else np.asarray(correction_velocity, float)
    if correction.shape != (3,) or not np.isfinite(correction).all():
        raise ValueError("Invalid correction velocity")
    times = (0., skew, 0.)
    eyes = [-np.asarray(c["R"]).T @ np.asarray(c["t"]) for c in cams]
    points, pixels = [], []
    for row in visibility.targets():
        if row["face"] != "top":
            continue
        p = np.asarray(row["point"])
        moved = [p + velocity*t for t in times]
        if not all(visibility.classify(q, eye, blockers, workpiece+velocity*t) == "visible"
                   for q, eye, t in zip(moved, eyes, times, strict=True)):
            continue
        points.append(p)
        pixels.append([stereo.camera.project(c, q) for c, q in zip(cams, moved, strict=True)])
    if len(points) < 3:
        return dict(status="unresolved", landmarks=len(points))

    def fit(compensate):
        # Express each moving point's projection in the reference-time world frame.
        effective = [dict(c, t=(np.asarray(c["t"]) + np.asarray(c["R"]) @ (correction*t)).tolist())
                     for c, t in zip(cams[:2], times[:2], strict=True)] if compensate else cams[:2]
        observed = [stereo.camera.triangulate(effective, uv[:2]) for uv in pixels]
        rotation, translation = pose.rigid_fit(points, observed)
        center = rotation @ visibility.CENTER + translation
        angle = np.degrees(np.arccos(np.clip((np.trace(rotation)-1)/2, -1, 1)))
        heldout = max(np.linalg.norm(stereo.camera.project(cams[2], rotation @ p+translation)-uv[2])
                      for p, uv in zip(points, pixels, strict=True))
        return dict(center_mm=float(np.linalg.norm(center-visibility.CENTER)*1000),
                    rotation_deg=float(angle), heldout_px=float(heldout))
    try:
        label = "known_velocity_oracle" if correction_velocity is None else "estimated_velocity"
        return dict(status="measured", landmarks=len(points), uncompensated=fit(False),
                    **{label: fit(True)})
    except ValueError as exc:
        return dict(status="unresolved", landmarks=len(points), reason=str(exc))


def audit():
    blob = visibility.gripper.reference()
    cams = layout.cameras(layout.LAYOUTS["front"])
    rows = []
    for direction, velocity in VELOCITIES.items():
        for skew in SKEWS_S:
            result = evaluate(blob, cams, velocity, skew)
            fit = result.get("uncompensated", {})
            passes = (result["status"] == "measured" and result["landmarks"] >= layout.MIN_LANDMARKS
                      and fit["center_mm"] <= stereo.POSITION_LIMIT_MM
                      and fit["rotation_deg"] <= layout.ROTATION_LIMIT_DEG)
            rows.append(dict(direction=direction, velocity_m_s=list(velocity), skew_s=skew,
                             result=result, passes=passes))
    return dict(schema="daedalus.app_stereo_time_skew.v1",
                gripper_sha256=visibility.gripper.choose.aperture.digest(blob),
                position_limit_mm=stereo.POSITION_LIMIT_MM, rotation_limit_deg=layout.ROTATION_LIMIT_DEG,
                min_landmarks=layout.MIN_LANDMARKS, rows=rows,
                scope="Noise-free synthetic moving workpiece with fixed gripper and calibrated cameras. "
                      "The oracle uses exact velocity and timestamps. No APP or hardware result.")


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, allow_nan=False))
