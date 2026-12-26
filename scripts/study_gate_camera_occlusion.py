"""Screen gate occlusion of a pallet face from one fixed inspection point."""
import json

import numpy as np

from scripts.prepare_workcell_gate_transfer import build
from scripts.review_workcell_gate_return import NAMES, pose, read_scene, sha, source_blob

EYES = {"low": [1.8, .38, -.45], "raised": [1.8, .8, -.45]}
TIMES = (.4, .5, .53, .6, .75)
GRID = (7, 5)


def intersects_segment(eye, target, box):
    center, half, rotation, _ = box
    start = rotation.T @ (eye-center)
    direction = rotation.T @ (target-eye)
    lo, hi = 0., 1. - 1e-9
    for s, d, h in zip(start, direction, half, strict=True):
        if abs(d) < 1e-12:
            if abs(s) > h:
                return False
        else:
            a, b = sorted(((-h-s)/d, (h-s)/d))
            lo, hi = max(lo, a), min(hi, b)
            if lo > hi:
                return False
    return bool(hi >= lo)


def sample(scene, time, eye):
    gate, pallet = [pose(scene[name], time) for name in NAMES]
    center, half, rotation, _ = pallet
    # Cell centers on the local negative-Z face, viewed from negative world Z.
    out = []
    for y in (np.arange(GRID[1]) + .5)/GRID[1]*2-1:
        for x in (np.arange(GRID[0]) + .5)/GRID[0]*2-1:
            target = center + rotation @ np.array([x*half[0], y*half[1], -half[2]])
            out.append(intersects_segment(np.asarray(eye), target, gate))
    return out


def audit():
    source, delayed = source_blob(), build("late")
    a, b = read_scene(source), read_scene(delayed)
    rows = []
    for view, eye in EYES.items():
        for time in TIMES:
            ref, actual = sample(a, time, eye), sample(b, time, eye)
            rows.append(dict(view=view, time_s=time, source_occluded=sum(ref), delayed_occluded=sum(actual),
                             newly_occluded=sum(not x and y for x,y in zip(ref,actual,strict=True)),
                             newly_visible=sum(x and not y for x,y in zip(ref,actual,strict=True))))
    return dict(schema="daedalus.gate_camera_occlusion.v1", synthetic=True,
                source_sha256=sha(source), delayed_sha256=sha(delayed), eyes_m=EYES,
                grid=list(GRID), rows=rows,
                scope="Segments to cell centers on the pallet's local negative-Z face, "
                      "blocked by the gate's oriented bounding box only. No camera lens, "
                      "other occluders, rendered pixels or continuous visibility is assessed.")


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, allow_nan=False))
