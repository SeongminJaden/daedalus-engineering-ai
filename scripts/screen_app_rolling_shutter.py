"""Screen rolling-shutter timing in a synthetic stereo capture."""
import json

import numpy as np

from scripts import screen_app_stereo_time_skew as timing

READOUTS_S = (0., .005, .01, .02, .04)
MODES = {"same_direction": (1, 1), "opposed": (1, -1)}
HEIGHT = timing.visibility.RESOLUTION[1]


def sample(cam, point, velocity, readout, sign):
    """Solve the row-dependent exposure midpoint for a translating point."""
    t = 0.
    for _ in range(12):
        uv = timing.stereo.camera.project(cam, point+velocity*t)
        next_t = sign*readout*(uv[1]/(HEIGHT-1)-.5)
        if abs(next_t-t) < 1e-12:
            if not 0 <= uv[1] < HEIGHT:
                raise ValueError("Landmark outside sensor rows")
            return uv, t
        t = next_t
    raise ValueError("Row timing did not converge")


def evaluate(blob, cams, velocity, readout, signs):
    velocity = np.asarray(velocity, float)
    if (velocity.shape != (3,) or not np.isfinite(velocity).all() or not np.isfinite(readout)
            or readout < 0 or len(signs) != 2 or any(s not in (-1, 1) for s in signs)):
        raise ValueError("Invalid rolling-shutter motion")
    vis = timing.visibility
    blockers, workpiece = vis.geometry(blob)
    eyes = [-np.asarray(c["R"]).T @ np.asarray(c["t"]) for c in cams]
    points, observations, corrected, timestamps = [], [], [], []
    for row in vis.targets():
        if row["face"] != "top":
            continue
        point = np.asarray(row["point"])
        try:
            samples = [sample(c, point, velocity, readout, sign)
                       for c, sign in zip(cams[:2], signs, strict=True)]
        except ValueError:
            continue
        samples.append((timing.stereo.camera.project(cams[2], point), 0.))
        if not all(vis.classify(point+velocity*t, eye, blockers, workpiece+velocity*t) == "visible"
                   for (_, t), eye in zip(samples, eyes, strict=True)):
            continue
        uv = [p for p, _ in samples]
        effective = [dict(c, t=(np.asarray(c["t"])+np.asarray(c["R"]) @ (velocity*t)).tolist())
                     for c, (_, t) in zip(cams[:2], samples[:2], strict=True)]
        points.append(point)
        observations.append(uv)
        corrected.append(timing.stereo.camera.triangulate(effective, uv[:2]))
        timestamps.extend(t for _, t in samples[:2])
    if len(points) < 3:
        return dict(status="unresolved", landmarks=len(points))

    def fit(reconstructed):
        rotation, translation = timing.pose.rigid_fit(points, reconstructed)
        center = rotation @ vis.CENTER + translation
        return dict(center_mm=float(np.linalg.norm(center-vis.CENTER)*1000),
                    rotation_deg=float(np.degrees(np.arccos(np.clip((np.trace(rotation)-1)/2, -1, 1)))))
    try:
        raw = [timing.stereo.camera.triangulate(cams[:2], uv[:2]) for uv in observations]
        return dict(status="measured", landmarks=len(points), timestamp_range_s=[min(timestamps), max(timestamps)],
                    global_shutter_assumption=fit(raw), exact_row_time_oracle=fit(corrected))
    except ValueError as exc:
        return dict(status="unresolved", landmarks=len(points), reason=str(exc))


def audit():
    blob = timing.visibility.gripper.reference()
    cams = timing.layout.cameras(timing.layout.LAYOUTS["front"])
    rows = []
    for direction, velocity in timing.VELOCITIES.items():
        for mode, signs in MODES.items():
            for readout in READOUTS_S:
                result = evaluate(blob, cams, velocity, readout, signs)
                fit = result.get("global_shutter_assumption", {})
                passes = (result["status"] == "measured" and result["landmarks"] >= timing.layout.MIN_LANDMARKS
                          and fit["center_mm"] <= timing.stereo.POSITION_LIMIT_MM
                          and fit["rotation_deg"] <= timing.layout.ROTATION_LIMIT_DEG)
                rows.append(dict(direction=direction, mode=mode, readout_s=readout, result=result, passes=passes))
    return dict(schema="daedalus.app_rolling_shutter.v1", velocity_m_s={k:list(v) for k,v in timing.VELOCITIES.items()},
                position_limit_mm=timing.stereo.POSITION_LIMIT_MM,
                rotation_limit_deg=timing.layout.ROTATION_LIMIT_DEG, rows=rows,
                scope="Instantaneous row exposures on a constant-velocity synthetic workpiece. "
                      "The third camera is global shutter. Exact row-time correction is an oracle; "
                      "no sensor, detector or APP output is measured.")


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, allow_nan=False))
