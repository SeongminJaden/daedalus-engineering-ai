"""Measure orthographic target-ray blockage through a masked synthetic bushing."""
import argparse
import hashlib
import io
import json
from pathlib import Path

import numpy as np
from PIL import Image

from scripts import screen_web_alpha_mask as mask
from scripts import audit_web_uv_seams as seams
from scripts import compact_web_animation_keys as compact
from scripts import prepare_web_textured_bank as bank
from scripts import screen_web_bushing_instances as instances
from scripts.prepare_animated_slide import encode, parse


def trace(triangles, uv, alpha, rays, cutoff=.5, axis=1, factor=1., return_states=False):
    triangles, uv, rays = (np.asarray(v, float) for v in (triangles, uv, rays))
    if (triangles.ndim != 3 or triangles.shape[1:] != (3, 3) or uv.shape != (len(triangles), 3, 2)
            or rays.ndim != 2 or rays.shape[1] != 2 or not all(np.isfinite(a).all() for a in (triangles, uv, rays))):
        raise ValueError("Invalid projected ray geometry")
    if axis not in (0, 1, 2):
        raise ValueError("Invalid camera axis")
    # Orthographic rays travel along the positive selected axis.
    xy = triangles[:, :, [i for i in range(3) if i != axis]]
    a, e, f = xy[:, 0], xy[:, 1]-xy[:, 0], xy[:, 2]-xy[:, 0]
    det = e[:, 0]*f[:, 1]-e[:, 1]*f[:, 0]
    valid = np.abs(det) > 1e-15
    inv = np.divide(1., det, out=np.zeros_like(det), where=valid)
    geometric = visible = first_discarded = 0
    states = []
    for ray in rays:
        d = ray-a
        u = (d[:, 0]*f[:, 1]-d[:, 1]*f[:, 0])*inv
        v = (e[:, 0]*d[:, 1]-e[:, 1]*d[:, 0])*inv
        hit = valid & (u >= 0) & (v >= 0) & (u+v <= 1)
        if not hit.any():
            states.append("outside_geometry")
            continue
        geometric += 1
        weights = np.column_stack((1-u[hit]-v[hit], u[hit], v[hit]))
        coords = np.einsum("ij,ijk->ik", weights, uv[hit])
        alpha_values = mask.sample_repeat(alpha, coords)/255
        accepted = mask.coverage(alpha_values, "MASK", cutoff, factor)
        depths = np.einsum("ij,ij->i", weights, triangles[hit, :, axis])
        first_discarded += int(not accepted[np.argmin(depths)])
        if accepted.any():
            visible += 1
            states.append("blocked")
        else:
            states.append("through_mask")
    result = dict(rays=len(rays), geometric_blocked=geometric, mask_blocked=visible,
                  mask_revealed=geometric-visible, first_surface_discarded=first_discarded)
    return (result, states) if return_states else result


def source_blob():
    source, _ = bank.bank.choose.export.candidate()
    base = compact.compact(bank.build(bank.bank.build(source, 12)))
    base, _ = instances.instance(base)
    blob = mask.variant(base, "MASK")
    doc, data = parse(blob)
    node, = [n for n in doc["nodes"] if n.get("name") == mask.NAME]
    primitive, = doc["meshes"][node["mesh"]]["primitives"]
    doc["materials"][primitive["material"]]["doubleSided"] = True
    return encode(doc, data)


def audit():
    blob = source_blob()
    doc, data = parse(blob)
    triangles, uv, image = seams.node_arrays(doc, data, mask.NAME)
    view = doc["bufferViews"][doc["images"][image]["bufferView"]]
    offset = view.get("byteOffset", 0)
    with Image.open(io.BytesIO(data[offset:offset+view["byteLength"]])) as im:
        alpha = np.array(im.convert("RGBA").getchannel("A"))
    axis = (np.arange(32)+.5)/32
    views = {}
    for name, direction in (("axial", 1), ("side", 0)):
        projected = triangles[:, :, [i for i in range(3) if i != direction]]
        low, high = projected.min(axis=(0, 1)), projected.max(axis=(0, 1))
        rays = np.array([low+(high-low)*[x,y] for x in axis for y in axis])
        views[name] = trace(triangles, uv, alpha, rays, axis=direction)
    return dict(schema="daedalus.web_mask_camera.v1", source_sha256=hashlib.sha256(blob).hexdigest(),
                node=mask.NAME, views=views,
                scope="Local orthographic axial and side rays through one static bushing, double-sided. "
                      "A virtual target plane behind it is visible when all intersections fail the "
                      "alpha test. No other scene geometry, rendered pixels or WEB output is measured.")


def export(path):
    blob = source_blob()
    expected = json.loads(Path("docs/physical_ai/web-mask-camera-v1.json").read_text())["source_sha256"]
    digest = hashlib.sha256(blob).hexdigest()
    if digest != expected:
        raise ValueError("Synthetic source digest changed")
    with path.open("xb") as stream:
        stream.write(blob)
    return dict(path=str(path), sha256=digest, bytes=len(blob), submitted=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, help="Write a new synthetic source GLB")
    args = parser.parse_args()
    print(json.dumps(export(args.output) if args.output else audit(), indent=2, allow_nan=False))
