"""Compare local tag-pivot rotation channels independently of mesh simplification."""
import argparse
import json
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation, Slerp

from scripts import tag_turn_step_control as control

tag = control.tag
TIMES = np.arange(9) / 8


def channel_data(blob):
    doc, raw = tag.parse(blob)
    clip, = doc["animations"]
    node, = [i for i, n in enumerate(doc["nodes"]) if n.get("name") == "tag17-pivot"]
    track, = [c for c in clip["channels"] if c["target"] == {"node": node, "path": "rotation"}]
    sampler = clip["samplers"][track["sampler"]]
    t = tag.accessor(doc, raw, sampler["input"], 5126, "SCALAR", 1, "<f4").ravel()
    q = tag.accessor(doc, raw, sampler["output"], 5126, "VEC4", 4, "<f4")
    if (len(t) != len(q) or len(t) < 2 or not np.isfinite(t).all()
            or t[0] != 0 or t[-1] != 1 or not np.all(np.diff(t) > 0)
            or not np.allclose(np.linalg.norm(q, axis=1), 1, atol=1e-6, rtol=0)):
        raise ValueError("Invalid clock or rotation samples")
    rotations = Rotation.from_quat(q)
    mode = sampler.get("interpolation", "LINEAR")
    return t, rotations, mode


def interpolate(data, times):
    t, rotations, mode = data
    if mode == "LINEAR":
        return Slerp(t, rotations)(times)
    if mode == "STEP":
        return rotations[np.searchsorted(t, times, side="right") - 1]
    raise ValueError("Unsupported interpolation")


def sample(blob):
    return interpolate(channel_data(blob), TIMES)


def edge_errors(source, candidate):
    left, right = channel_data(source), channel_data(candidate)
    keys = np.union1d(left[0], right[0])[1:]
    before = np.nextafter(keys.astype(float), 0.)
    def errors(times):
        delta = interpolate(left, times).inv() * interpolate(right, times)
        return np.rad2deg(delta.magnitude()).tolist()
    return dict(keys_s=keys.tolist(), before_deg=errors(before), at_deg=errors(keys))


def audit(candidate, *, edges=False):
    source = tag.build()
    expected = json.loads((Path(__file__).resolve().parents[1] /
                           "docs/physical_ai/workcell-tag-turn-v1.json").read_bytes())
    if tag.sha(source) != expected["candidate_sha256"]:
        raise ValueError("Unexpected source")
    if edges:
        return dict(schema="daedalus.tag_pivot_edges.v1", source_sha256=tag.sha(source),
                    candidate_sha256=tag.sha(candidate), **edge_errors(source, candidate),
                    scope="Local rotation at and immediately before nonzero keys. No rendering.")
    delta = np.rad2deg((sample(source).inv() * sample(candidate)).magnitude())
    return dict(schema="daedalus.tag_pivot_channel.v1", source_sha256=tag.sha(source),
                candidate_sha256=tag.sha(candidate), times_s=TIMES.tolist(),
                local_rotation_error_deg=delta.tolist(), max_key_deg=float(max(delta[::2])),
                max_midpoint_deg=float(max(delta[1::2])),
                scope="Local rotation only. World transforms, visibility and mesh identity unassessed.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate", nargs="?", type=Path)
    parser.add_argument("--edges", action="store_true", help="Compare both sides of key transitions")
    args = parser.parse_args()
    blob = args.candidate.read_bytes() if args.candidate else control.build()[0]
    print(json.dumps(audit(blob, edges=args.edges), indent=2, allow_nan=False))
