"""Compare root-node translation tracks in a locally supplied GLB with the workcell source."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

from scripts.prepare_animated_slide import parse
from scripts.prepare_complex_workcell_motion import TRACKS, build


def tracks(blob, names=TRACKS):
    doc, data = parse(blob)
    roots = set(doc["scenes"][doc.get("scene", 0)]["nodes"])
    clips = doc.get("animations", [])
    if len(clips) > 1:
        raise ValueError("Multiple clips require explicit correspondence")
    clip = clips[0] if clips else {"channels": [], "samplers": []}

    def read(index, kind, width):
        a = doc["accessors"][index]
        view = doc["bufferViews"][a["bufferView"]]
        if (a["componentType"] != 5126 or a["type"] != kind or "sparse" in a
                or view["buffer"] != 0 or "byteStride" in view or a.get("normalized", False)):
            raise ValueError("Unsupported animation accessor")
        offset = a.get("byteOffset", 0)
        size = a["count"] * width * 4
        if offset < 0 or size > view["byteLength"] - offset:
            raise ValueError("Animation accessor exceeds its buffer view")
        values = np.frombuffer(data, dtype="<f4", count=a["count"]*width,
                               offset=view.get("byteOffset", 0)+offset).reshape(-1,width)
        if not np.isfinite(values).all():
            raise ValueError("Nonfinite animation")
        return values

    result = {}
    for name in names:
        matches = [i for i,n in enumerate(doc["nodes"]) if n.get("name") == name]
        if len(matches) != 1:
            result[name] = None
            continue
        idx = matches[0]
        node = doc["nodes"][idx]
        if (idx not in roots or any(idx in n.get("children", []) for n in doc["nodes"])
                or "matrix" in node or node.get("rotation", [0,0,0,1]) != [0,0,0,1]
                or node.get("scale", [1,1,1]) != [1,1,1]):
            result[name] = None
            continue
        channels = [c for c in clip["channels"] if c["target"].get("node") == idx
                    and c["target"].get("path") == "translation"]
        if len(channels) > 1:
            raise ValueError("Duplicate translation channels")
        if not channels:
            xyz = np.asarray(node.get("translation", [0,0,0]), dtype=float)
            if xyz.shape != (3,) or not np.isfinite(xyz).all():
                raise ValueError("Invalid static translation")
            result[name] = ("static", np.array([0.]), xyz[None,:])
            continue
        sampler = clip["samplers"][channels[0]["sampler"]]
        if sampler.get("interpolation", "LINEAR") != "LINEAR":
            raise ValueError("Unsupported translation interpolation")
        t = read(sampler["input"], "SCALAR", 1)[:,0]
        xyz = read(sampler["output"], "VEC3", 3)
        if len(t) < 1 or len(t) != len(xyz) or t[0] < 0 or np.any(np.diff(t) <= 0):
            raise ValueError("Invalid translation keyframes")
        result[name] = ("linear", t, xyz)
    return result


def audit(candidate):
    source, _ = build()
    baseline, returned = tracks(source), tracks(candidate)
    rows = {}
    for name in TRACKS:
        ref, actual = baseline[name], returned[name]
        if actual is None:
            rows[name] = dict(status="unresolved_correspondence", max_error_mm=None)
            continue
        times = sorted({0., 1., *(float(t) for t in ref[1] if 0 <= t <= 1),
                        *(float(t) for t in actual[1] if 0 <= t <= 1)})
        def values(track):
            return np.column_stack([np.interp(times, track[1], track[2][:,i]) for i in range(3)])
        errors = np.linalg.norm(values(ref)-values(actual), axis=1)*1000
        worst = int(np.argmax(errors))
        rows[name] = dict(status="channel_present" if actual[0]=="linear" else "static_without_channel",
                          max_error_mm=float(errors[worst]), worst_time_s=times[worst])
    return dict(schema="daedalus.workcell_motion_return.v1",
                source_sha256=hashlib.sha256(source).hexdigest(),
                candidate_sha256=hashlib.sha256(candidate).hexdigest(), tracks=rows,
                scope="Root translation only over source seconds 0–1; geometry and playback unverified")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate", type=Path)
    args = parser.parse_args()
    print(json.dumps(audit(args.candidate.read_bytes()), indent=2, allow_nan=False))
