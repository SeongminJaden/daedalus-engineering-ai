"""Measure the focused raster response to a known synthetic pin translation."""
import json

import numpy as np

from scripts.audit_web_target_raster import TARGET, compare
from scripts.prepare_animated_slide import encode, parse
from scripts.prepare_complex_workcell_motion import build


def shift_target(blob, displacement_m):
    """Append a new translation accessor without modifying shared source data."""
    delta = np.asarray(displacement_m, dtype=float)
    if delta.shape != (3,) or not np.isfinite(delta).all() or np.linalg.norm(delta) > .01:
        raise ValueError("Expected a finite displacement of at most 10 mm")
    doc, data = parse(blob)
    clip, = doc["animations"]
    nodes = [i for i, node in enumerate(doc["nodes"]) if node.get("name") == TARGET]
    if len(nodes) != 1:
        raise ValueError("Ambiguous target")
    channels = [c for c in clip["channels"] if c["target"] == dict(node=nodes[0], path="translation")]
    if len(channels) != 1:
        raise ValueError("Expected one target translation")
    sampler = clip["samplers"][channels[0]["sampler"]]
    # The generated source has distinct samplers and packed float32 VEC3 outputs.
    if sum(c["sampler"] == channels[0]["sampler"] for c in clip["channels"]) != 1:
        raise ValueError("Shared sampler")
    accessor = doc["accessors"][sampler["output"]]
    view = doc["bufferViews"][accessor["bufferView"]]
    if (accessor["componentType"] != 5126 or accessor["type"] != "VEC3"
            or view["buffer"] != 0 or "byteStride" in view or "sparse" in accessor):
        raise ValueError("Unsupported target accessor")
    offset = view.get("byteOffset", 0) + accessor.get("byteOffset", 0)
    xyz = np.frombuffer(data, dtype="<f4", count=3*accessor["count"], offset=offset).reshape(-1, 3)
    values = np.asarray(xyz + delta, dtype="<f4")
    if len(data) % 4:
        raise ValueError("Unaligned source buffer")
    doc["bufferViews"].append(dict(buffer=0, byteOffset=len(data), byteLength=values.nbytes))
    doc["accessors"].append(dict(bufferView=len(doc["bufferViews"])-1, componentType=5126,
                                 count=len(values), type="VEC3",
                                 min=values.min(axis=0).tolist(), max=values.max(axis=0).tolist()))
    sampler["output"] = len(doc["accessors"])-1
    data += values.tobytes()
    doc["buffers"][0]["byteLength"] = len(data)
    return encode(doc, data)


def audit():
    source, _ = build()
    return dict(schema="daedalus.web_target_depth_control.v1", displacement_m=[0, .001, 0],
                identity=compare(source), shifted=compare(shift_target(source, [0, .001, 0])))


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, allow_nan=False))
