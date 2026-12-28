"""Sample known payload cell centers through the fixed overhead camera."""
import io
import json
from pathlib import Path

import numpy as np
from PIL import Image

from scripts import audit_tag_turn_orientation as orientation
from scripts.prepare_complex_workcell import TAG_RGB_SHA256

audit = orientation.audit
tag = audit.tag


def projection(blob, camera):
    # The pinned plate is parallel to the sensor throughout each control.
    corners = [(0, 1), (1, 1), (0, 0), (1, 0)]
    a, b, c, d = [tag.project(audit.trajectory(blob, uv), **camera)[0] for uv in corners]
    if not np.allclose(b+c-a, d, atol=1e-6, rtol=0):
        raise ValueError("Expected affine overhead projection")
    return a, np.stack((b-a, c-a), axis=2)


def mismatches(reference, candidate, pixels):
    origin, basis = reference
    offset, axes = candidate
    uv = (np.indices((6, 6))[::-1].reshape(2, -1) + 2.5) / 10
    probes = np.floor(origin[:, :, None] + basis @ uv) + .5
    observed = np.linalg.solve(axes, probes - offset[:, :, None])
    if not np.all((observed >= 0) & (observed < 1)):
        raise ValueError("Payload probe outside tag")
    x, y = (observed * 160).astype(int).transpose(1, 0, 2)
    col, row = (uv * 160).astype(int)
    return pixels[y, x] != pixels[row, col]


def sample(reference, candidate, pixels):
    return np.count_nonzero(mismatches(reference, candidate, pixels), axis=1).tolist()


def inputs():
    blob = tag.build()
    receipt = json.loads((Path(__file__).resolve().parents[1] /
                          "docs/physical_ai/workcell-tag-turn-v1.json").read_bytes())
    if tag.sha(blob) != receipt["candidate_sha256"]:
        raise ValueError("Unexpected tag source")
    doc, raw = tag.parse(blob)
    image, = doc["images"]
    view = doc["bufferViews"][image["bufferView"]]
    start = view["byteOffset"]
    rgb = np.asarray(Image.open(io.BytesIO(raw[start:start+view["byteLength"]])).convert("RGB"))
    if rgb.shape != (160,160,3) or tag.sha(rgb.tobytes()) != TAG_RGB_SHA256:
        raise ValueError("Changed tag texture")
    return blob, receipt["camera"], rgb[:, :, 0]


def report():
    blob, camera, pixels = inputs()
    ref = projection(blob, camera)
    cases = {}
    for key, candidate in (("identity", blob), ("step", audit.channel.control.build()[0]),
                           ("pivot", audit.control.shifted(blob, .003)), ("mirror", orientation.mirror(blob))):
        pose = projection(candidate, camera)
        cases[key] = dict(sha256=tag.sha(candidate), wrong_cells=sample(ref, pose, pixels))
    return dict(schema="daedalus.tag_payload.v1", times_s=audit.channel.TIMES.tolist(), cells=36,
                cases=cases, scope="Source-locked pixel centers with nearest sampling on the synthetic plate. "
                "No pose refit, filtering, occlusion, detector or service output.")


if __name__ == "__main__":
    print(json.dumps(report(), indent=2, allow_nan=False))
