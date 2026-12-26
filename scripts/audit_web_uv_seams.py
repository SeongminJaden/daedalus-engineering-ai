"""Check interpolated texture appearance across the workcell bank's UV seams."""
import hashlib
import json

import numpy as np

from scripts import prepare_web_textured_bank as bank
from scripts import screen_web_texture_encoding as images
from scripts.prepare_animated_slide import encode, parse

WEIGHTS = np.array([[1/3, 1/3, 1/3], [.5, .5, 0], [0, .5, .5], [.5, 0, .5]])


def sample(image, uv):
    """Bilinear glTF sampling with repeating U and clamped V."""
    rgb = np.asarray(image.convert("RGB"), dtype=float)
    h, w = rgb.shape[:2]
    uv = np.asarray(uv, float)
    if uv.shape[-1] != 2 or not np.isfinite(uv).all():
        raise ValueError("Invalid texture coordinates")
    x = uv[..., 0]*w-.5
    y = np.clip(uv[..., 1]*h-.5, 0, h-1)
    x0, y0 = np.floor(x).astype(int), np.floor(y).astype(int)
    dx, dy = (x-x0)[..., None], (y-y0)[..., None]
    a, b = rgb[y0, x0 % w], rgb[y0, (x0+1) % w]
    c, d = rgb[np.minimum(y0+1, h-1), x0 % w], rgb[np.minimum(y0+1, h-1), (x0+1) % w]
    return (a*(1-dx)+b*dx)*(1-dy)+(c*(1-dx)+d*dx)*dy


def node_arrays(doc, data, name):
    node, = [n for n in doc["nodes"] if n.get("name") == name]
    primitive, = doc["meshes"][node["mesh"]]["primitives"]
    p = bank.accessor(doc, data, primitive["attributes"]["POSITION"], 5126, "VEC3", 3, "<f4")
    uv = bank.accessor(doc, data, primitive["attributes"]["TEXCOORD_0"], 5126, "VEC2", 2, "<f4")
    f = bank.accessor(doc, data, primitive["indices"], 5125, "SCALAR", 1, "<u4").reshape(-1, 3)
    mat = doc["materials"][primitive["material"]]
    texture = doc["textures"][mat["pbrMetallicRoughness"]["baseColorTexture"]["index"]]
    return p[f], uv[f], texture["source"]


def compare(reference, supplied):
    a, ad = parse(reference)
    b, bd = parse(supplied)
    image_a, image_b = images.image_at(reference), images.image_at(supplied)
    image_ids = (images.target_image(a), images.target_image(b))
    rows = []
    for name in bank.bank.NAMES[:12]:
        pa, ua, ia = node_arrays(a, ad, name)
        pb, ub, ib = node_arrays(b, bd, name)
        if ia != image_ids[0] or ib != image_ids[1] or not np.array_equal(pa, pb):
            raise ValueError("Unresolved texture or triangle correspondence")
        u0, u1 = np.einsum("ki,nij->nkj", WEIGHTS, ua), np.einsum("ki,nij->nkj", WEIGHTS, ub)
        c0, c1 = sample(image_a, u0), sample(image_b, u1)
        error = np.abs(c0-c1).mean(axis=2)
        seam = np.ptp(ua[:, :, 0], axis=1) < .5
        crossed = seam & (np.ptp(np.mod(ua[:, :, 0], 1.), axis=1) > .5)
        rows.append(dict(node=name, triangles=len(pa), seam_triangles=int(crossed.sum()),
                         mean_rgb_error=float(error.mean()), max_rgb_error=float(error.max()),
                         max_seam_rgb_error=float(error[crossed].max()) if crossed.any() else None,
                         invalid_reference_spans=int((~seam).sum())))
    return rows


def wrap_control(blob):
    doc, data = parse(blob)
    raw = bytearray(data)
    for name in bank.bank.NAMES[:12]:
        node, = [n for n in doc["nodes"] if n.get("name") == name]
        primitive, = doc["meshes"][node["mesh"]]["primitives"]
        ac = doc["accessors"][primitive["attributes"]["TEXCOORD_0"]]
        view = doc["bufferViews"][ac["bufferView"]]
        uv = np.frombuffer(raw, dtype="<f4", count=ac["count"]*2,
                           offset=view["byteOffset"]).reshape(-1, 2)
        uv[:, 0] %= 1
        ac["min"], ac["max"] = uv.min(axis=0).tolist(), uv.max(axis=0).tolist()
    return encode(doc, bytes(raw))


def audit():
    source, manifest = bank.bank.choose.export.candidate()
    base = bank.build(bank.bank.build(source, 12))
    control = wrap_control(base)
    identity, damaged = compare(base, base), compare(base, control)
    return dict(schema="daedalus.web_uv_seam_control.v1", source_sha256=manifest["glb_sha256"],
                textured_sha256=hashlib.sha256(base).hexdigest(),
                control_sha256=hashlib.sha256(control).hexdigest(), identity=identity, wrapped=damaged,
                scope="Barycentric centroid and edge-midpoint bilinear RGB samples on identical "
                      "triangles. The control wraps seam vertices before interpolation, creating "
                      "a discontinuity. No renderer or WEB result is measured.")


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, allow_nan=False))
