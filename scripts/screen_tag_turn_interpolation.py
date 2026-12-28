"""Quantify between-key landmark error if a tag turn is held until each key."""
import json
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation, Slerp

from scripts import prepare_workcell_tag_turn as tag


def report():
    blob = tag.build()
    source = json.loads((Path(__file__).resolve().parents[1] /
                         "docs/physical_ai/workcell-tag-turn-v1.json").read_bytes())
    if tag.sha(blob) != source["candidate_sha256"] or tag.report(blob) != source:
        raise ValueError("Changed tag source or projection")
    doc, raw = tag.parse(blob)
    sampler = doc["animations"][0]["samplers"][-1]
    quats = tag.accessor(doc, raw, sampler["output"], 5126, "VEC4", 4, "<f4")
    rotations = Rotation.from_quat(quats)
    times = np.asarray(source["times_s"])
    mid = (times[:-1] + times[1:]) / 2
    interp = Slerp(times, rotations)
    # The overhead camera views the plane normally. A quarter turn spans
    # sqrt(2) times the projected radius of the landmark.
    radius = source["projected_landmark_shift_px"][-1] / np.sqrt(2)
    def error(t):
        held = rotations[np.searchsorted(times, t, side="right") - 1]
        angle = (held.inv() * interp(t)).magnitude()
        return (2 * radius * np.sin(angle / 2)).tolist()

    return dict(schema="daedalus.tag_turn_interpolation.v1",
                candidate_sha256=source["candidate_sha256"], midpoint_s=mid.tolist(),
                projected_radius_px=float(radius), step_error_px=error(mid),
                key_error_px=error(times),
                scope="Synthetic STEP versus source LINEAR. No occlusion, detector or service measurement.")


if __name__ == "__main__":
    print(json.dumps(report(), indent=2, allow_nan=False))
