"""Screen synchronized stereo exposure for motion blur on a synthetic workpiece."""
import json

import numpy as np

from scripts import screen_app_stereo_time_skew as timing

EXPOSURES_S = (.002, .005, .01, .02)
SPEEDS_M_S = (.2, .5)
BLUR_LIMIT_PX = 2.
WEIGHTS = np.array([1., 2., 2., 2., 1.])/8


def evaluate(blob, cams, velocity, exposure):
    velocity = np.asarray(velocity, float)
    if (velocity.shape != (3,) or not np.isfinite(velocity).all()
            or not np.isfinite(exposure) or exposure < 0):
        raise ValueError("Invalid exposure or velocity")
    vis = timing.visibility
    blockers, workpiece = vis.geometry(blob)
    eyes = [-np.asarray(c["R"]).T @ np.asarray(c["t"]) for c in cams]
    times = np.linspace(-exposure/2, exposure/2, 5)
    points, centroids, blurs = [], [], []
    for target in vis.targets():
        if target["face"] != "top":
            continue
        point = np.asarray(target["point"])
        samples = [point+velocity*t for t in times]
        if not all(vis.classify(p, eye, blockers, workpiece+velocity*t) == "visible"
                   for t, p in zip(times, samples, strict=True) for eye in eyes):
            continue
        pixels = np.array([[timing.stereo.camera.project(c, p) for c in cams] for p in samples])
        points.append(point)
        centroids.append(np.tensordot(WEIGHTS, pixels, axes=(0, 0)))
        # A sampled path diameter also handles nonlinear projection along a line.
        blurs.extend(np.linalg.norm(pixels[:, None]-pixels[None, :], axis=-1).max(axis=(0, 1)))
    if len(points) < 3:
        return dict(status="unresolved", landmarks=len(points))
    try:
        reconstructed = [timing.stereo.camera.triangulate(cams[:2], uv[:2]) for uv in centroids]
        rotation, translation = timing.pose.rigid_fit(points, reconstructed)
        center = rotation @ vis.CENTER + translation
        angle = np.degrees(np.arccos(np.clip((np.trace(rotation)-1)/2, -1, 1)))
        return dict(status="measured", landmarks=len(points), max_blur_px=float(max(blurs)),
                    center_error_mm=float(np.linalg.norm(center-vis.CENTER)*1000),
                    rotation_error_deg=float(angle))
    except ValueError as exc:
        return dict(status="unresolved", landmarks=len(points), reason=str(exc))


def audit():
    blob = timing.visibility.gripper.reference()
    cams = timing.layout.cameras(timing.layout.LAYOUTS["front"])
    rows = []
    for direction, unit in (("lateral", (1, 0, 0)), ("longitudinal", (0, 1, 0))):
        for speed in SPEEDS_M_S:
            for exposure in EXPOSURES_S:
                result = evaluate(blob, cams, np.asarray(unit)*speed, exposure)
                passes = (result["status"] == "measured"
                          and result["landmarks"] >= timing.layout.MIN_LANDMARKS
                          and result["max_blur_px"] <= BLUR_LIMIT_PX
                          and result["center_error_mm"] <= timing.stereo.POSITION_LIMIT_MM
                          and result["rotation_error_deg"] <= timing.layout.ROTATION_LIMIT_DEG)
                rows.append(dict(direction=direction, speed_m_s=speed, exposure_s=exposure,
                                 result=result, passes=passes))
    return dict(schema="daedalus.app_stereo_exposure.v1", blur_limit_px=BLUR_LIMIT_PX,
                position_limit_mm=timing.stereo.POSITION_LIMIT_MM,
                rotation_limit_deg=timing.layout.ROTATION_LIMIT_DEG, rows=rows,
                scope="Synchronized global shutters, constant translation and five temporal samples. "
                      "Centroids assume uniform exposure and known landmark correspondence. "
                      "No image detector, lighting, rolling shutter or APP result is measured.")


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, allow_nan=False))
