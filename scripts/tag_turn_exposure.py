"""Centered box exposures of the synthetic rotating plate at interval midpoints."""
import json
from pathlib import Path

import numpy as np

from scripts import tag_turn_pose as pose


def integrate(camera, origin, axes, pixels, guard, sweep_deg, samples):
    if samples < 1:
        raise ValueError("Expected positive sample count")
    if sweep_deg == 0:
        return pose.study.frame(camera, origin, axes, pixels, guard)
    center = origin + axes.mean(axis=1)
    total = np.zeros((camera["height"], camera["width"]), dtype=np.float32)
    for theta in np.deg2rad(sweep_deg * ((np.arange(samples) + .5) / samples - .5)):
        c, s = np.cos(theta), np.sin(theta)
        rotated = np.array([[c, -s], [s, c]]) @ axes
        total += pose.study.frame(camera, center - rotated.mean(axis=1), rotated, pixels, guard)
    return np.rint(total / samples).astype(np.uint8)


def report():
    import cv2
    from scripts.prepare_fiducial_target import detect

    view = pose.study.view
    payload = view.payload
    source, base, pixels = payload.inputs()
    lens = json.loads((Path(__file__).resolve().parents[1] / "docs/physical_ai/tag-lens-v1.json").read_bytes())
    if lens["source_sha256"] != payload.tag.sha(source):
        raise ValueError("Unexpected plate")
    camera = view.camera_at(dict(base, vfov_deg=lens["selected_vfov_deg"]), lens["offset_m"])
    guard = view.guard.guard(np.asarray(base["target"]), 70)
    xy, _ = payload.tag.project(guard.reshape(-1, 3), **camera)
    dictionary = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_APRILTAG_36h11)
    origins, bases = payload.projection(source, camera)
    times = payload.audit.channel.TIMES
    rows = []
    for i in range(1, len(times), 2):
        angle = pose.angle(bases[i, :, 0])
        sweep = pose.delta(pose.angle(bases[i+1, :, 0]), pose.angle(bases[i-1, :, 0]))
        rate = sweep / (times[i+1] - times[i-1])
        for duration in (0, 1/120, 1/30, 1/15, 1/8):
            for n in ((9, 27, 81) if duration and rate else (1,)):
                image = integrate(camera, origins[i], bases[i], pixels, xy, rate * duration, n)
                ids, corners = detect(image, dictionary)
                rows.append(dict(time_s=float(times[i]), exposure_s=duration, samples=n, ids=ids,
                                 sweep_deg=float(rate * duration),
                                 error_deg=pose.delta(pose.observed(ids, corners), angle)))
    return dict(schema="daedalus.tag_exposure.v1", opencv=cv2.__version__, source_sha256=lens["source_sha256"],
                vfov_deg=camera["vfov_deg"], offset_m=lens["offset_m"], frames=rows,
                scope="Source only. Uniform temporal samples of a guarded planar tag in grayscale. "
                      "Angles measured against the exposure midpoint. No noise or rolling shutter.")


if __name__ == "__main__":
    print(json.dumps(report(), indent=2, allow_nan=False))
