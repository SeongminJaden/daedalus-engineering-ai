"""Estimate a material point from detected tag corners in the guarded view."""
import json
from pathlib import Path

import numpy as np

from scripts import tag_turn_pose as pose


def locate(ids, corners, uv):
    if ids != [17]:
        return None
    # Black square spans eight of ten cells. Convert OpenCV centers to pixel edges.
    points = np.asarray(corners[0], dtype=float).reshape(4, 2) + .5
    u, v = (np.array([uv[0], 1 - uv[1]]) - .1) / .8
    return np.array([(1-u)*(1-v), u*(1-v), u*v, (1-u)*v]) @ points


def report():
    receipt = json.loads((Path(__file__).resolve().parents[1] /
                          "docs/physical_ai/workcell-tag-turn-v1.json").read_bytes())
    uv = receipt["landmark_uv"]
    payload = pose.study.view.payload
    source = payload.tag.build()
    if payload.tag.sha(source) != receipt["candidate_sha256"]:
        raise ValueError("Unexpected source")
    a, b, c = [payload.audit.trajectory(source, point)[0] for point in ((0, 1), (1, 1), (0, 0))]
    plate_mm = 1000 * np.column_stack((b-a, c-a))

    def score(ids, corners, axes, original):
        origin, basis = original

        def error(target):
            measured = locate(ids, corners, target)
            if measured is None:
                return None
            deviation = np.linalg.solve(basis, measured - origin) - [target[0], 1-target[1]]
            return float(np.linalg.norm(plate_mm @ deviation))

        return dict(ids=ids, center_error_mm=error([.5, .5]), landmark_error_mm=error(uv))

    result = pose.evaluate(score, "daedalus.tag_registration.v1",
                           "Synthetic guarded detector estimates against LINEAR material points. "
                                 "Known plate geometry and source plane calibration. No depth estimation.")
    result["landmark_uv"] = uv
    return result


if __name__ == "__main__":
    print(json.dumps(report(), indent=2, allow_nan=False))
