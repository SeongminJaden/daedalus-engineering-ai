"""Add two staggered pin translation tracks to the registered high-detail workcell."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

from scripts.prepare_animated_slide import encode, parse

SOURCE = Path(__file__).resolve().parents[1] / "docs/physical_ai/complex-workcell-002.glb"
SHA = "e6d08990e13db08b46be728a7e1a78532b8223049aeb573d0eb4898b8b3ff032"
TRACKS = {"pin-00-0": [0, .03, .03, 0, 0], "pin-01-0": [0, 0, .03, .03, 0]}
TIMES = [0, .25, .5, .75, 1]


def build():
    source = SOURCE.read_bytes()
    if hashlib.sha256(source).hexdigest() != SHA:
        raise ValueError("Unexpected workcell source")
    doc, data = parse(source)
    if doc.get("animations") or len(doc["buffers"]) != 1:
        raise ValueError("Expected a static single-buffer source")
    samplers, channels = [], []

    def append(values, kind):
        nonlocal data
        arr = np.asarray(values, dtype="<f4")
        if kind == "SCALAR":
            arr = arr.reshape(-1, 1)
        view = len(doc["bufferViews"])
        doc["bufferViews"].append(dict(buffer=0, byteOffset=len(data), byteLength=arr.nbytes))
        idx = len(doc["accessors"])
        doc["accessors"].append(dict(bufferView=view, componentType=5126, count=len(arr), type=kind,
                                      min=arr.min(axis=0).tolist(), max=arr.max(axis=0).tolist()))
        data += arr.tobytes()
        return idx

    times = append(TIMES, "SCALAR")
    for name, heights in TRACKS.items():
        matches = [i for i,n in enumerate(doc["nodes"]) if n.get("name") == name]
        if len(matches) != 1:
            raise ValueError("Ambiguous target node")
        node = matches[0]
        if (node not in doc["scenes"][doc.get("scene", 0)]["nodes"]
                or any(k in doc["nodes"][node] for k in ("matrix", "translation", "rotation", "scale"))):
            raise ValueError("Expected an identity scene-root target")
        output = append([[0, h, 0] for h in heights], "VEC3")
        channels.append(dict(sampler=len(samplers), target=dict(node=node, path="translation")))
        samplers.append(dict(input=times, output=output, interpolation="LINEAR"))
    doc["buffers"][0]["byteLength"] = len(data)
    doc["animations"] = [dict(name="staggered-pin-lift", samplers=samplers, channels=channels)]
    return encode(doc, data), source


def sample(blob, time):
    """Decode the generated track accessors and evaluate their linear translations."""
    doc, binary = parse(blob)
    if not np.isfinite(time) or not 0 <= time <= 1:
        raise ValueError("Time outside clip")
    def accessor(index, width):
        a = doc["accessors"][index]
        v = doc["bufferViews"][a["bufferView"]]
        if a["componentType"] != 5126 or v["buffer"] != 0 or "byteStride" in v:
            raise ValueError("Unsupported accessor")
        offset = v.get("byteOffset", 0) + a.get("byteOffset", 0)
        return np.frombuffer(binary, dtype="<f4", count=a["count"]*width, offset=offset).reshape(-1,width)
    clip, = doc["animations"]
    result = {}
    for channel in clip["channels"]:
        sampler = clip["samplers"][channel["sampler"]]
        if channel["target"]["path"] != "translation" or sampler["interpolation"] != "LINEAR":
            raise ValueError("Unsupported channel")
        t = accessor(sampler["input"], 1)[:,0]
        xyz = accessor(sampler["output"], 3)
        if len(t) != len(xyz) or np.any(np.diff(t) <= 0):
            raise ValueError("Invalid keyframes")
        name = doc["nodes"][channel["target"]["node"]]["name"]
        if name in result:
            raise ValueError("Duplicate channel target")
        result[name] = [float(np.interp(time, t, xyz[:,i])) for i in range(3)]
    return result


def manifest(animated, frozen):
    return dict(schema="daedalus.workcell_motion.v1", source_sha256=SHA,
                animated_sha256=hashlib.sha256(animated).hexdigest(), animated_bytes=len(animated),
                frozen_sha256=hashlib.sha256(frozen).hexdigest(), times_s=TIMES,
                tracks_y_m=TRACKS, samples={str(t):sample(animated,t) for t in (0,.125,.25,.5,.75,1)},
                scope="Synthetic local translations in a high-detail static workcell. No service result.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    animated, frozen = build()
    args.output.mkdir(parents=True, exist_ok=True)
    (args.output / "workcell-motion.glb").write_bytes(animated)
    (args.output / "workcell-static.glb").write_bytes(frozen)
    print(json.dumps(manifest(animated, frozen), indent=2, allow_nan=False))
