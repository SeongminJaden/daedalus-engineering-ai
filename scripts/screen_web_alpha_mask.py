"""Check glTF alpha-mask coverage on a synthetic textured workcell bushing."""
import hashlib
import io
import json

import numpy as np
from PIL import Image

from scripts import compact_web_animation_keys as compact
from scripts import prepare_web_textured_bank as bank
from scripts import screen_web_texture_encoding as images
from scripts import screen_web_bushing_instances as instances
from scripts import audit_web_uv_seams as seams
from scripts.prepare_animated_slide import encode, parse

NAME = bank.bank.NAMES[1]


def coverage(alpha, mode, cutoff=.5, factor=1.):
    alpha = np.asarray(alpha, float)
    if (not alpha.size or not np.isfinite(alpha).all() or np.any((alpha < 0) | (alpha > 1))
            or not np.isfinite(factor) or not 0 <= factor <= 1 or not np.isfinite(cutoff) or not 0 <= cutoff <= 1):
        raise ValueError("Invalid alpha or material factor")
    if mode == "OPAQUE":
        return np.ones(alpha.shape, dtype=bool)
    if mode == "MASK":
        return alpha*factor >= cutoff
    raise ValueError("Blend requires a compositing model")


def sample_repeat(alpha, uv):
    pixels = np.asarray(alpha, dtype=float)
    uv = np.asarray(uv, dtype=float)
    if pixels.ndim != 2 or not pixels.size or uv.shape[-1] != 2 or not np.isfinite(uv).all():
        raise ValueError("Invalid texture or UV coordinates")
    h, w = pixels.shape
    x, y = uv[..., 0]*w-.5, uv[..., 1]*h-.5
    ix, iy = np.floor(x).astype(int), np.floor(y).astype(int)
    dx, dy = x-ix, y-iy
    return ((pixels[iy % h, ix % w]*(1-dx)+pixels[iy % h, (ix+1) % w]*dx)*(1-dy)
            +(pixels[(iy+1) % h, ix % w]*(1-dx)+pixels[(iy+1) % h, (ix+1) % w]*dx)*dy)


def variant(blob, mode):
    doc, data = parse(blob)
    node, = [n for n in doc["nodes"] if n.get("name") == NAME]
    mesh = json.loads(json.dumps(doc["meshes"][node["mesh"]]))
    primitive, = mesh["primitives"]
    material = json.loads(json.dumps(doc["materials"][primitive["material"]]))
    if mode not in ("MASK", "OPAQUE"):
        raise ValueError("Unsupported control")
    rgb = images.image_at(blob).convert("RGBA")
    pixels = np.array(rgb)
    y, x = np.indices(pixels.shape[:2])
    # Procedural apertures on the cylindrical texture, with no external assets.
    pixels[:, :, 3] = np.where(((x % 32)-15.5)**2+((y % 32)-15.5)**2 < 10**2, 0, 255)
    stream = io.BytesIO()
    Image.fromarray(pixels).save(stream, format="PNG")
    png = stream.getvalue()
    data += bytes(-len(data) % 4)
    view = len(doc["bufferViews"])
    doc["bufferViews"].append(dict(buffer=0, byteOffset=len(data), byteLength=len(png)))
    data += png
    image = len(doc["images"])
    doc["images"].append(dict(bufferView=view, mimeType="image/png"))
    texture = len(doc["textures"])
    doc["textures"].append(dict(source=image))
    material["pbrMetallicRoughness"]["baseColorTexture"] = dict(index=texture)
    material["alphaMode"] = mode
    material["alphaCutoff"] = .5
    primitive["material"] = len(doc["materials"])
    doc["materials"].append(material)
    node["mesh"] = len(doc["meshes"])
    doc["meshes"].append(mesh)
    doc["buffers"][0]["byteLength"] = len(data)
    return compact.compact(encode(doc, data))


def measure(blob):
    doc, data = parse(blob)
    _, uv, _ = seams.node_arrays(doc, data, NAME)
    node, = [n for n in doc["nodes"] if n.get("name") == NAME]
    primitive, = doc["meshes"][node["mesh"]]["primitives"]
    mat = doc["materials"][primitive["material"]]
    tex = doc["textures"][mat["pbrMetallicRoughness"]["baseColorTexture"]["index"]]
    view = doc["bufferViews"][doc["images"][tex["source"]]["bufferView"]]
    offset = view.get("byteOffset", 0)
    with Image.open(io.BytesIO(data[offset:offset+view["byteLength"]])) as image:
        alpha = image.convert("RGBA").getchannel("A")
    samples = np.einsum("ki,nij->nkj", seams.WEIGHTS, uv)
    sampled = sample_repeat(alpha, samples)/255
    factor = mat["pbrMetallicRoughness"].get("baseColorFactor", [1,1,1,1])[3]
    visible = coverage(sampled, mat.get("alphaMode", "OPAQUE"), mat.get("alphaCutoff", .5), factor)
    return dict(triangles=len(uv), samples=int(visible.size), visible=int(visible.sum()),
                discarded=int((~visible).sum()))


def audit():
    source, _ = bank.bank.choose.export.candidate()
    base = compact.compact(bank.build(bank.bank.build(source, 12)))
    base, _ = instances.instance(base)
    rows = {}
    for mode in ("MASK", "OPAQUE"):
        blob = variant(base, mode)
        rows[mode] = dict(sha256=hashlib.sha256(blob).hexdigest(), **measure(blob))
    return dict(schema="daedalus.web_alpha_mask.v1", node=NAME, rows=rows,
                scope="Procedural alpha apertures sampled at triangle centroids and edge midpoints. "
                      "The opaque control ignores alpha. This is material-space coverage, not "
                      "camera visibility, rendered pixels or a WEB result.")


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, allow_nan=False))
