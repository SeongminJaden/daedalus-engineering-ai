"""Compare directed image angles under two glTF interpolation modes."""
import json
from pathlib import Path

import numpy as np

from scripts import tag_turn_decode as study


def angle(vector):
    x, y = vector
    if x == y == 0:
        raise ValueError("Undefined marker direction")
    return float(np.degrees(np.arctan2(y, x)))


def observed(ids, corners):
    if ids != [17]:
        return None
    tl, tr, br, bl = corners[0].reshape(4, 2)
    return angle((tr - tl) + (br - bl))


def delta(a, b):
    if a is None or b is None:
        return None
    return (a - b + 180) % 360 - 180


def evaluate(score, schema, scope):
    import cv2
    from scripts.prepare_fiducial_target import detect

    view = study.view
    payload = view.payload
    source, base, pixels = payload.inputs()
    step = payload.audit.channel.control.build()[0]
    lens = json.loads((Path(__file__).resolve().parents[1] / "docs/physical_ai/tag-lens-v1.json").read_bytes())
    if lens["source_sha256"] != payload.tag.sha(source):
        raise ValueError("Unexpected plate")
    camera = view.camera_at(dict(base, vfov_deg=lens["selected_vfov_deg"]), lens["offset_m"])
    guard = view.guard.guard(np.asarray(base["target"]), 70)
    xy, _ = payload.tag.project(guard.reshape(-1, 3), **camera)
    dictionary = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_APRILTAG_36h11)
    poses = [zip(*payload.projection(blob, camera), strict=True) for blob in (source, step)]
    rows = []
    for t, original, held in zip(payload.audit.channel.TIMES.tolist(), *poses, strict=True):
        row = dict(time_s=t)
        for label, (origin, axes) in (("linear", original), ("step", held)):
            frame = study.frame(camera, origin, axes, pixels, xy)
            ids, corners = detect(frame, dictionary)
            row[label] = score(ids, corners, axes, original)
        rows.append(row)
    return dict(schema=schema, opencv=cv2.__version__, source_sha256=lens["source_sha256"],
                step_sha256=payload.tag.sha(step), vfov_deg=camera["vfov_deg"], offset_m=lens["offset_m"],
                scope=scope,
                frames=rows)


def report():
    def score(ids, corners, axes, original):
        return dict(ids=ids, projected_deg=angle(axes[:, 0]), detected_deg=observed(ids, corners))

    result = evaluate(score, "daedalus.tag_pose.v1",
                      "Synthetic guarded image angles, clockwise from image right. Null for ambiguous or missing ID 17.")
    for row in result["frames"]:
        for key in ("projected_deg", "detected_deg"):
            row["step_minus_linear_" + key] = delta(row["step"][key], row["linear"][key])
    return result


if __name__ == "__main__":
    print(json.dumps(report(), indent=2, allow_nan=False))
