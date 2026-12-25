"""Add one coupled screw and head motion to the synthetic threaded workcell."""
import argparse
import json
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation, Slerp

from scripts.prepare_animated_slide import encode, parse
from scripts.prepare_web_threaded_fixture import PITCH, STATIONS, build, digest


def animated():
    base = build()
    doc, data = parse(base)
    if doc.get("animations") or len(doc["buffers"]) != 1:
        raise ValueError("Expected static single-buffer fixture")
    roots = doc["scenes"][doc.get("scene", 0)]["nodes"]
    children = []
    x, z = STATIONS[0]
    pivot = np.array([x, .75, z])
    for name in ("thread-screw-0", "thread-head-0"):
        matches = [i for i,n in enumerate(doc["nodes"]) if n.get("name") == name]
        if len(matches) != 1:
            raise ValueError("Ambiguous screw component")
        idx = matches[0]
        if (idx not in roots or any(k in doc["nodes"][idx] for k in ("matrix", "translation", "rotation", "scale"))
                or any(idx in n.get("children", []) for n in doc["nodes"])):
            raise ValueError("Expected identity scene-root component")
        roots.remove(idx)
        doc["nodes"][idx]["translation"] = (-pivot).tolist()
        children.append(idx)
    parent = len(doc["nodes"])
    doc["nodes"].append(dict(name="thread-drive-0", translation=pivot.tolist(), children=children))
    roots.append(parent)

    def append(values, kind):
        nonlocal data
        arr = np.asarray(values, dtype="<f4")
        if len(data) % 4:
            raise ValueError("Unaligned buffer")
        view = len(doc["bufferViews"])
        doc["bufferViews"].append(dict(buffer=0, byteOffset=len(data), byteLength=arr.nbytes))
        idx = len(doc["accessors"])
        doc["accessors"].append(dict(bufferView=view, componentType=5126, count=len(arr), type=kind,
                                     min=arr.min(axis=0).tolist(), max=arr.max(axis=0).tolist()))
        data += arr.tobytes()
        return idx

    turns = np.arange(5)/4
    times = append(turns[:,None], "SCALAR")
    translation = np.broadcast_to(pivot, (len(turns),3)).copy()
    translation[:,1] += PITCH*turns
    rotations = np.column_stack((np.zeros(5), np.sin(np.pi*turns), np.zeros(5), np.cos(np.pi*turns)))
    outputs = (append(translation, "VEC3"), append(rotations, "VEC4"))
    doc["animations"] = [dict(name="thread-drive-turn", samplers=[dict(input=times, output=o, interpolation="LINEAR")
                             for o in outputs], channels=[dict(sampler=i, target=dict(node=parent, path=p))
                             for i,p in enumerate(("translation", "rotation"))])]
    doc["buffers"][0]["byteLength"] = len(data)
    return encode(doc, data), base


def sample(blob, time):
    if not np.isfinite(time) or not 0 <= time <= 1:
        raise ValueError("Time outside clip")
    doc, data = parse(blob)
    clip, = doc["animations"]
    values = {}
    targets = set()
    def read(idx, kind, width):
        a = doc["accessors"][idx]
        v = doc["bufferViews"][a["bufferView"]]
        size = a["count"]*width*4
        offset = a.get("byteOffset", 0)
        if (a["type"] != kind or a["componentType"] != 5126 or v["buffer"] != 0 or "byteStride" in v
                or "sparse" in a or offset < 0 or size > v["byteLength"]-offset):
            raise ValueError("Unsupported animation accessor")
        arr = np.frombuffer(data, dtype="<f4", count=a["count"]*width,
                            offset=v.get("byteOffset",0)+offset).reshape(-1,width).astype(float)
        if not np.isfinite(arr).all():
            raise ValueError("Nonfinite animation")
        return arr
    for c in clip["channels"]:
        target = c["target"]
        node, path = target["node"], target["path"]
        if path not in ("translation", "rotation") or (node,path) in targets:
            raise ValueError("Unsupported or duplicate channel")
        targets.add((node,path))
        s = clip["samplers"][c["sampler"]]
        if s.get("interpolation") != "LINEAR":
            raise ValueError("Unsupported interpolation")
        t = read(s["input"], "SCALAR", 1)[:,0]
        arr = read(s["output"], "VEC3" if path == "translation" else "VEC4", 3 if path == "translation" else 4)
        if len(t) != len(arr) or len(t)<2 or np.any(np.diff(t)<=0) or time<t[0] or time>t[-1]:
            raise ValueError("Invalid keyframes")
        values[path] = (np.array([np.interp(time,t,arr[:,i]) for i in range(3)]) if path == "translation"
                        else Slerp(t, Rotation.from_quat(arr))([time]).as_matrix()[0])
        if len({n for n,p in targets}) != 1:
            raise ValueError("Expected one animated node")
    if set(values) != {"translation", "rotation"}:
        raise ValueError("Missing channel")
    node = doc["nodes"][next(iter(targets))[0]]
    if node.get("name") != "thread-drive-0":
        raise ValueError("Unexpected animated node")
    return values["translation"], values["rotation"]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True, help="New GLB file; never overwrite")
    args = parser.parse_args()
    blob, base = animated()
    with args.output.open("xb") as out:
        out.write(blob)
    print(json.dumps(dict(sha256=digest(blob), bytes=len(blob), base_sha256=digest(base)), indent=2))
