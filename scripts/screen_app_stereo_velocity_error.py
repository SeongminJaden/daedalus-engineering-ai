"""Measure sensitivity of stereo time correction to velocity estimation error."""
import json

import numpy as np

from scripts import screen_app_stereo_time_skew as timing

RELATIVE_ERRORS = (-1., -.5, -.25, -.1, 0., .1, .25, .5, 1.)
SKEWS = (-.02, .02)


def audit():
    blob = timing.visibility.gripper.reference()
    cams = timing.layout.cameras(timing.layout.LAYOUTS["front"])
    rows = []
    for direction, velocity in timing.VELOCITIES.items():
        for skew in SKEWS:
            for error in RELATIVE_ERRORS:
                estimate = np.asarray(velocity)*(1+error)
                result = timing.evaluate(blob, cams, velocity, skew, estimate)
                fit = result.get("estimated_velocity", {})
                passes = (result["status"] == "measured"
                          and result["landmarks"] >= timing.layout.MIN_LANDMARKS
                          and fit["center_mm"] <= timing.stereo.POSITION_LIMIT_MM
                          and fit["rotation_deg"] <= timing.layout.ROTATION_LIMIT_DEG)
                rows.append(dict(direction=direction, skew_s=skew, relative_velocity_error=error,
                                 estimated_velocity_m_s=estimate.tolist(), result=result, passes=passes))
    return dict(schema="daedalus.app_stereo_velocity_error.v1",
                position_limit_mm=timing.stereo.POSITION_LIMIT_MM,
                rotation_limit_deg=timing.layout.ROTATION_LIMIT_DEG,
                min_landmarks=timing.layout.MIN_LANDMARKS, rows=rows,
                scope="Noise-free synthetic images with known constant workpiece velocity and timestamps. "
                      "Only the velocity estimate is perturbed. No estimator or APP behavior is measured.")


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, allow_nan=False))
