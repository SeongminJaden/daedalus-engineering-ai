"""Detect a valid STEP sampler where the registered workcell expects linear motion."""
import json

import numpy as np

from scripts import audit_web_channel_candidate as candidate
from scripts import export_web_channel_candidate as export
from scripts.audit_complex_workcell_motion_return import tracks
from scripts.prepare_animated_slide import encode, parse


def stepped_pin(blob):
    doc, data = parse(blob)
    clip, = doc["animations"]
    node, = [i for i, n in enumerate(doc["nodes"]) if n.get("name") == "pin-00-0"]
    channel, = [c for c in clip["channels"] if c["target"] == dict(node=node, path="translation")]
    sampler = clip["samplers"][channel["sampler"]]
    if sampler.get("interpolation", "LINEAR") != "LINEAR":
        raise ValueError("Expected linear source")
    channel["sampler"] = len(clip["samplers"])
    clip["samplers"].append(dict(sampler, interpolation="STEP"))
    return encode(doc, data)


def audit():
    reference, manifest = export.candidate()
    supplied = stepped_pin(reference)
    doc, _ = parse(supplied)
    channel, = [c for c in doc["animations"][0]["channels"]
                if doc["nodes"][c["target"]["node"]]["name"] == "pin-00-0"]
    if doc["animations"][0]["samplers"][channel["sampler"]]["interpolation"] != "STEP":
        raise ValueError("Missing STEP control")
    _, keys, xyz = tracks(reference)["pin-00-0"]
    rows = []
    for time in (0., .125, .25, .625, .75, 1.):
        index = max(0, int(np.searchsorted(keys, time, side="right")) - 1)
        linear = np.array([np.interp(time, keys, xyz[:, i]) for i in range(3)])
        rows.append(dict(time_s=time, linear_xyz_m=linear.tolist(), step_xyz_m=xyz[index].tolist(),
                         error_mm=float(np.linalg.norm(linear - xyz[index])*1000)))
    status = candidate.audit(supplied)["status"]
    if status != "unresolved_motion":
        raise ValueError("Unsupported interpolation was not rejected")
    return dict(schema="daedalus.web_channel_step_control.v1",
                reference_sha256=manifest["glb_sha256"], supplied_sha256=export.spacing.digest(supplied),
                channel_contract=candidate.inspect(supplied), rows=rows,
                candidate_status=status,
                scope="Analytic samples of glTF STEP versus LINEAR translation. The general return audit "
                      "rejects unsupported interpolation. No rendered or service result is measured.")


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, allow_nan=False))
