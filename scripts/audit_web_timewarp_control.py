"""Measure coordinated lift under a single-channel synthetic timing change."""
import json

import numpy as np

from scripts.audit_web_coordinated_lift import audit
from scripts.prepare_animated_slide import encode, parse
from scripts.prepare_complex_workcell_motion import TRACKS, build


def warp_second(blob, exponent):
    if exponent not in (.5, 2.):
        raise ValueError("Expected registered time warp exponent")
    doc, data = parse(blob)
    clip, = doc["animations"]
    node_ids = [i for i, node in enumerate(doc["nodes"]) if node.get("name") == list(TRACKS)[1]]
    if len(node_ids) != 1:
        raise ValueError("Ambiguous second pin")
    channels = [c for c in clip["channels"] if c["target"] == dict(node=node_ids[0], path="translation")]
    if len(channels) != 1:
        raise ValueError("Expected one translation")
    old = clip["samplers"][channels[0]["sampler"]]
    accessor = doc["accessors"][old["input"]]
    view = doc["bufferViews"][accessor["bufferView"]]
    if (accessor["componentType"] != 5126 or accessor["type"] != "SCALAR"
            or view["buffer"] != 0 or "byteStride" in view):
        raise ValueError("Unsupported time accessor")
    offset = view.get("byteOffset", 0) + accessor.get("byteOffset", 0)
    times = np.frombuffer(data, dtype="<f4", count=accessor["count"], offset=offset)
    if times[0] != 0 or times[-1] != 1 or np.any(np.diff(times) <= 0) or len(data) % 4:
        raise ValueError("Expected aligned clip on [0, 1]")
    warped = np.power(times, exponent).astype("<f4")
    if np.any(np.diff(warped) <= 0):
        raise ValueError("Warp collapsed keyframes")
    doc["bufferViews"].append(dict(buffer=0, byteOffset=len(data), byteLength=warped.nbytes))
    doc["accessors"].append(dict(bufferView=len(doc["bufferViews"])-1, componentType=5126,
                                 count=len(warped), type="SCALAR", min=[0.], max=[1.]))
    doc["animations"][0]["samplers"].append(dict(old, input=len(doc["accessors"])-1))
    channels[0]["sampler"] = len(clip["samplers"])-1
    data += warped.tobytes()
    doc["buffers"][0]["byteLength"] = len(data)
    return encode(doc, data)


def controls():
    source, _ = build()
    return dict(schema="daedalus.web_timewarp_control.v1", mapping="second pin key times: sqrt(t) or t^2",
                identity=audit(source), delayed=audit(warp_second(source, .5)),
                advanced=audit(warp_second(source, 2.)),
                scope="Local synthetic timing intervention. No service output or contact is measured.")


if __name__ == "__main__":
    print(json.dumps(controls(), indent=2, allow_nan=False))
