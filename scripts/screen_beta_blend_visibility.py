"""Screen alpha-blended bushing visibility on a synthetic WEB source.

The returned coefficient is the background contribution under straight-alpha
over compositing. It is not optical transmission or a detector score.
"""
import argparse
import hashlib
import io
import json
from pathlib import Path

import numpy as np
from PIL import Image

from scripts import audit_web_uv_seams as seams
from scripts import screen_web_alpha_mask as mask
from scripts import screen_web_mask_camera as fixture
from scripts.prepare_animated_slide import parse, encode

GRID = 24


def source():
    blob = fixture.source_blob()
    doc, data = parse(blob)
    node, = [n for n in doc["nodes"] if n.get("name") == mask.NAME]
    primitive, = doc["meshes"][node["mesh"]]["primitives"]
    mat = doc["materials"][primitive["material"]]
    mat["alphaMode"] = "BLEND"
    mat["pbrMetallicRoughness"]["baseColorFactor"] = [1., 1., 1., .5]
    mat.pop("alphaCutoff", None)
    return encode(doc, data)


def transmission(triangles, uv, alpha, rays, axis, factor, mode="BLEND", cutoff=.5):
    triangles, uv, rays = (np.asarray(v, dtype=float) for v in (triangles, uv, rays))
    if (axis not in (0, 1, 2) or triangles.ndim != 3 or triangles.shape[1:] != (3, 3)
            or uv.shape != triangles.shape[:2]+(2,) or rays.ndim != 2 or rays.shape[1] != 2
            or not all(np.isfinite(x).all() for x in (triangles, uv, rays))
            or not np.isfinite(factor) or not 0 <= factor <= 1):
        raise ValueError("Invalid blend inputs")
    if mode not in ("BLEND", "MASK", "OPAQUE") or not np.isfinite(cutoff) or not 0 <= cutoff <= 1:
        raise ValueError("Invalid alpha mode or cutoff")
    xy = triangles[:, :, [i for i in range(3) if i != axis]]
    a, e, f = xy[:, 0], xy[:, 1]-xy[:, 0], xy[:, 2]-xy[:, 0]
    det = e[:, 0]*f[:, 1]-e[:, 1]*f[:, 0]
    valid = np.abs(det) > 1e-15
    inv = np.divide(1., det, out=np.zeros_like(det), where=valid)
    rows = []
    for ray in rays:
        d = ray-a
        u = (d[:, 0]*f[:, 1]-d[:, 1]*f[:, 0])*inv
        v = (e[:, 0]*d[:, 1]-e[:, 1]*d[:, 0])*inv
        hit = valid & (u >= 0) & (v >= 0) & (u+v <= 1)
        if not hit.any():
            rows.append(dict(layers=0, background=1.))
            continue
        weights = np.column_stack((1-u[hit]-v[hit], u[hit], v[hit]))
        coords = np.einsum("ij,ijk->ik", weights, uv[hit])
        opacity = mask.sample_repeat(alpha, coords)/255*factor
        if not np.isfinite(opacity).all() or np.any((opacity < 0) | (opacity > 1)):
            raise ValueError("Invalid sampled alpha")
        if mode == "MASK":
            opacity = (opacity >= cutoff).astype(float)
        elif mode == "OPAQUE":
            opacity = np.ones_like(opacity)
        depths = np.einsum("ij,ij->i", weights, triangles[hit, :, axis])
        order = np.argsort(depths)
        layers = []
        for i in order:
            if layers and abs(depths[i]-layers[-1][0]) <= 1e-9:
                if abs(opacity[i]-layers[-1][1]) > 1e-6:
                    raise ValueError("Ambiguous coincident surface alpha")
                continue
            layers.append((depths[i], opacity[i]))
        rows.append(dict(layers=len(layers), background=float(np.prod([1-a for _, a in layers]))))
    return rows


def audit():
    blob = source()
    doc, data = parse(blob)
    triangles, uv, image = seams.node_arrays(doc, data, mask.NAME)
    node, = [n for n in doc["nodes"] if n.get("name") == mask.NAME]
    primitive, = doc["meshes"][node["mesh"]]["primitives"]
    material = doc["materials"][primitive["material"]]
    if material.get("alphaMode") != "BLEND" or not material.get("doubleSided"):
        raise ValueError("Expected double-sided blend")
    factor = material["pbrMetallicRoughness"]["baseColorFactor"][3]
    view = doc["bufferViews"][doc["images"][image]["bufferView"]]
    offset = view.get("byteOffset", 0)
    with Image.open(io.BytesIO(data[offset:offset+view["byteLength"]])) as im:
        alpha = np.array(im.convert("RGBA").getchannel("A"))
    views = {}
    phases = (np.arange(GRID)+.5)/GRID
    for name, axis in (("axial", 1), ("side", 0)):
        xy = triangles[:, :, [i for i in range(3) if i != axis]]
        low, high = xy.min(axis=(0, 1)), xy.max(axis=(0, 1))
        rays = np.array([low+(high-low)*[x, y] for x in phases for y in phases])
        rows = transmission(triangles, uv, alpha, rays, axis, factor)
        hit = [r for r in rows if r["layers"]]
        views[name] = dict(rays=len(rows), geometric_hits=len(hit),
                           partially_transmitting=sum(0 < r["background"] < 1 for r in hit),
                           mean_background_on_hits=float(np.mean([r["background"] for r in hit])) if hit else None,
                           opaque_control_background_on_hits=0. if hit else None,
                           max_layers=max((r["layers"] for r in hit), default=0))
    return dict(schema="daedalus.beta_blend_visibility.v1", source_sha256=hashlib.sha256(blob).hexdigest(),
                grid=GRID, alpha_factor=factor, views=views, service_result=False,
                scope="Double-sided isolated synthetic bushing, fixed orthographic rays and a virtual "
                      "background. Coincident triangle hits are merged. Straight-alpha background "
                      "coefficient excludes lighting, refraction, other objects and detector behavior.")


def export(path):
    blob = source()
    expected = json.loads((Path(__file__).resolve().parents[1] /
                           "docs/physical_ai/beta-blend-visibility-v1.json").read_text())["source_sha256"]
    digest = hashlib.sha256(blob).hexdigest()
    if digest != expected:
        raise ValueError("Synthetic source differs from pinned report")
    with Path(path).open("xb") as stream:
        stream.write(blob)
    return dict(sha256=digest, bytes=len(blob), submitted=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, help="Write a new verified synthetic GLB")
    args = parser.parse_args()
    print(json.dumps(export(args.output) if args.output else audit(), indent=2, allow_nan=False))
