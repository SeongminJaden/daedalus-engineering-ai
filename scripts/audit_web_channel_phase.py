"""Isolate a one-pin timing change in the selected synthetic workcell."""
import json

import numpy as np

from scripts import audit_web_capture_return as capture
from scripts import audit_web_channel_candidate as candidate
from scripts import export_web_channel_candidate as export
from scripts.prepare_animated_slide import encode, parse

TIMES = (.25, .3125, .375)


def delayed_pin(blob):
    doc, binary = parse(blob)
    clip, = doc["animations"]
    node, = [i for i, n in enumerate(doc["nodes"]) if n.get("name") == "pin-01-0"]
    channel, = [c for c in clip["channels"] if c["target"] == dict(node=node, path="translation")]
    sampler = clip["samplers"][channel["sampler"]]
    accessor = doc["accessors"][sampler["input"]]
    view = doc["bufferViews"][accessor["bufferView"]]
    if (accessor["type"] != "SCALAR" or accessor["componentType"] != 5126
            or accessor["count"] != 5 or view["buffer"] != 0 or "byteStride" in view
            or "sparse" in accessor):
        raise ValueError("Unexpected time accessor")
    times = np.frombuffer(binary, dtype="<f4", count=5,
                          offset=view.get("byteOffset", 0) + accessor.get("byteOffset", 0)).copy()
    if times.tolist() != [0., .25, .5, .75, 1.]:
        raise ValueError("Unexpected source clock")
    times[1:-1] += .1
    if len(binary) % 4:
        raise ValueError("Unaligned GLB buffer")
    view_id = len(doc["bufferViews"])
    doc["bufferViews"].append(dict(buffer=0, byteOffset=len(binary), byteLength=times.nbytes))
    accessor_id = len(doc["accessors"])
    doc["accessors"].append(dict(bufferView=view_id, componentType=5126, count=5, type="SCALAR",
                                 min=[0.], max=[1.]))
    binary += times.tobytes()
    doc["buffers"][0]["byteLength"] = len(binary)
    channel["sampler"] = len(clip["samplers"])
    clip["samplers"].append(dict(sampler, input=accessor_id))
    return encode(doc, binary)


def audit():
    reference, manifest = export.candidate()
    supplied = delayed_pin(reference)
    camera = capture.compare(supplied, TIMES, reference=reference)
    if camera["status"] != "measured":
        raise ValueError("Unresolved camera comparison")
    return dict(schema="daedalus.web_channel_phase_control.v1",
                reference_sha256=manifest["glb_sha256"], supplied_sha256=export.spacing.digest(supplied),
                contract=candidate.inspect(supplied), motion=candidate.motion(reference, supplied),
                camera=dict(times_s=list(TIMES), lost_times_s=camera["lost_times_s"],
                            added_times_s=camera["added_times_s"], rows=camera["rows"]),
                scope="Synthetic one-pin interior keyframe delay. Geometry and channel inventory are unchanged. "
                      "Fixed rays at three times do not measure rendered detection or service output.")


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, allow_nan=False))
