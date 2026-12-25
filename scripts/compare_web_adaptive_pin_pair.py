"""Compare bounded moving-pin exposure against the registered source."""
import argparse
import json
from pathlib import Path

import numpy as np

from scripts.audit_web_adaptive_pin_pair import audit
from scripts.prepare_animated_slide import encode, parse
from scripts.prepare_complex_workcell_motion import TRACKS, build


def shift_second(source, dx):
    doc, data = parse(source)
    clip, = doc["animations"]
    node, = [i for i,n in enumerate(doc["nodes"]) if n.get("name") == list(TRACKS)[1]]
    channel, = [c for c in clip["channels"] if c["target"] == dict(node=node, path="translation")]
    sampler = dict(clip["samplers"][channel["sampler"]])
    acc = doc["accessors"][sampler["output"]]
    view = doc["bufferViews"][acc["bufferView"]]
    if (acc["componentType"] != 5126 or acc["type"] != "VEC3" or view["buffer"] != 0
            or "byteStride" in view or "sparse" in acc or len(data) % 4 or not np.isfinite(dx)):
        raise ValueError("Unsupported translation accessor")
    offset = view.get("byteOffset", 0)+acc.get("byteOffset", 0)
    xyz = np.frombuffer(data, dtype="<f4", count=acc["count"]*3, offset=offset).copy().reshape(-1,3)
    xyz[:,0] += dx
    doc["bufferViews"].append(dict(buffer=0, byteOffset=len(data), byteLength=xyz.nbytes))
    doc["accessors"].append(dict(bufferView=len(doc["bufferViews"])-1, componentType=5126,
                                 count=len(xyz), type="VEC3", min=xyz.min(axis=0).tolist(),
                                 max=xyz.max(axis=0).tolist()))
    sampler["output"] = len(doc["accessors"])-1
    clip["samplers"].append(sampler)
    channel["sampler"] = len(clip["samplers"])-1
    data += xyz.tobytes()
    doc["buffers"][0]["byteLength"] = len(data)
    return encode(doc, data)


def exposure_bounds(report):
    if report["status"] != "measured":
        return None
    d = report["duration_s"]
    return [d["at_or_below"], d["at_or_below"]+d["unresolved"]]


def compare(blob, threshold_mm=25., max_depth=3):
    source, _ = build()
    ref, actual = audit(source, threshold_mm, max_depth), audit(blob, threshold_mm, max_depth)
    a, b = exposure_bounds(ref), exposure_bounds(actual)
    delta = None
    if a is not None and b is not None:
        delta = [0., 0.] if source == blob else [b[0]-a[1], b[1]-a[0]]
    return dict(schema="daedalus.web_pin_pair_exposure.v1", source_sha256=ref["source_sha256"],
                supplied_sha256=actual["supplied_sha256"], threshold_mm=threshold_mm,
                source_exposure_s=a, supplied_exposure_s=b, delta_exposure_s=delta,
                source_status=ref["status"], supplied_status=actual["status"],
                scope="Conservative surface proximity duration bounds for two translating pins. "
                      "A threshold is a local screen, not contact or a safety verdict.")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("candidate", type=Path, nargs="?")
    args = p.parse_args()
    source, _ = build()
    result = compare(args.candidate.read_bytes()) if args.candidate else dict(
        identity=compare(source), shifted_20mm=compare(shift_second(source, -.02)))
    print(json.dumps(result, indent=2, allow_nan=False))
