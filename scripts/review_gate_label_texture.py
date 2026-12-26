"""Review the synthetic tag's base-color texture and UV binding on a gate scene."""
import io
import json
import struct

import numpy as np
from PIL import Image

from scripts import review_workcell_gate_return as gate
from scripts.prepare_animated_slide import parse, encode

NODE = "tag17"
PATCH = 16
PATCH_MAE_LIMIT = 12.


def extract(blob):
    if len(blob) > 256 * 1024 * 1024:
        raise ValueError("GLB exceeds local limit")
    doc, binary = parse(blob)
    if doc.get("extensionsRequired") or len(doc.get("buffers", [])) != 1 or "uri" in doc["buffers"][0]:
        raise ValueError("Unsupported GLB resources")
    node, = [n for n in doc["nodes"] if n.get("name") == NODE]
    primitive, = doc["meshes"][node["mesh"]]["primitives"]
    if primitive.get("extensions"):
        raise ValueError("Compressed primitives are unsupported")
    material = doc["materials"][primitive["material"]]
    pbr = material["pbrMetallicRoughness"]
    binding = pbr["baseColorTexture"]
    if binding.get("texCoord", 0) != 0 or binding.get("extensions"):
        raise ValueError("Unsupported texture coordinate binding")
    texture = doc["textures"][binding["index"]]
    image = doc["images"][texture["source"]]
    if "uri" in image:
        raise ValueError("External images are unsupported")
    view = doc["bufferViews"][image["bufferView"]]
    start, length = view.get("byteOffset", 0), view["byteLength"]
    if view["buffer"] != 0 or start < 0 or start+length > len(binary):
        raise ValueError("Image outside buffer")
    with Image.open(io.BytesIO(binary[start:start+length])) as decoded:
        if decoded.size != (160, 160):
            raise ValueError("Unexpected tag texture dimensions")
        pixels = np.asarray(decoded.convert("RGB"), dtype=float)

    def accessor(index, kind, width):
        a = doc["accessors"][index]
        v = doc["bufferViews"][a["bufferView"]]
        if (a["componentType"] != 5126 or a["type"] != kind or "sparse" in a or a.get("normalized")
                or v["buffer"] != 0 or a["count"] > 4096):
            raise ValueError("Unsupported tag accessor")
        offset, stride = a.get("byteOffset", 0), v.get("byteStride", width*4)
        if offset < 0 or stride < width*4 or offset+(a["count"]-1)*stride+width*4 > v["byteLength"]:
            raise ValueError("Tag accessor outside view")
        values = np.ndarray((a["count"], width), dtype="<f4", buffer=binary,
                            offset=v.get("byteOffset", 0)+offset, strides=(stride,4))
        if not len(values) or not np.isfinite(values).all():
            raise ValueError("Invalid tag values")
        return values

    xyz = accessor(primitive["attributes"]["POSITION"], "VEC3", 3)
    uv = accessor(primitive["attributes"]["TEXCOORD_0"], "VEC2", 2)
    if len(xyz) != len(uv):
        raise ValueError("Position and UV counts differ")
    # Ignore vertex ordering and duplicated seam vertices while preserving UV pairs.
    pairs = np.unique(np.rint(np.column_stack((xyz,uv))*1e7).astype("<i8"), axis=0)
    appearance = dict(base_color_factor=pbr.get("baseColorFactor", [1,1,1,1]),
                      alpha_mode=material.get("alphaMode", "OPAQUE"),
                      double_sided=material.get("doubleSided", False))
    return pixels, gate.sha(pairs.tobytes()), appearance


def _measure(candidate):
    source = gate.source_blob()
    a, auv, am = extract(source)
    b, buv, bm = extract(candidate)
    diff = np.abs(a-b)
    patches = [float(diff[y:y+PATCH,x:x+PATCH].mean())
               for y in range(0,160,PATCH) for x in range(0,160,PATCH)]
    return dict(schema="daedalus.gate_label_texture.v1", status="measured", source_sha256=gate.sha(source),
                output_sha256=gate.sha(candidate), node=NODE, dimensions=[160,160],
                uv_pairs_unchanged=auv == buv, material_factor_unchanged=am == bm,
                mean_rgb_error=float(diff.mean()), max_patch_mae=max(patches),
                patch_mae_limit=PATCH_MAE_LIMIT, changed_pixels=int(np.any(diff > 0, axis=2).sum()),
                passes=auv == buv and am == bm and max(patches) <= PATCH_MAE_LIMIT,
                scope="Decoded base-color RGB and position/UV pairs for one tag. "
                      "No lighting, rendered visibility, filtering or other material channels are assessed.")


def measure(candidate):
    try:
        return _measure(candidate)
    except (ValueError, KeyError, IndexError, TypeError, OSError, struct.error) as exc:
        return dict(schema="daedalus.gate_label_texture.v1", status="unresolved",
                    output_sha256=gate.sha(candidate), passes=False, reason=str(exc))


def blank_control():
    doc, binary = parse(gate.source_blob())
    image = doc["images"][0]
    stream = io.BytesIO()
    Image.new("RGB", (160,160), (0,0,0)).save(stream, format="PNG")
    payload = stream.getvalue()
    data = bytearray(binary)
    data.extend(bytes(-len(data)%4))
    doc["bufferViews"].append(dict(buffer=0, byteOffset=len(data), byteLength=len(payload)))
    image["bufferView"] = len(doc["bufferViews"])-1
    data.extend(payload)
    doc["buffers"][0]["byteLength"] = len(data)
    return encode(doc, bytes(data))


def shifted_uv_control():
    doc, binary = parse(gate.source_blob())
    node, = [n for n in doc["nodes"] if n.get("name") == NODE]
    primitive, = doc["meshes"][node["mesh"]]["primitives"]
    accessor = doc["accessors"][primitive["attributes"]["TEXCOORD_0"]]
    view = doc["bufferViews"][accessor["bufferView"]]
    if accessor["componentType"] != 5126 or accessor["type"] != "VEC2" or "byteStride" in view:
        raise ValueError("Unexpected UV control layout")
    data = bytearray(binary)
    offset = view.get("byteOffset", 0) + accessor.get("byteOffset", 0)
    uv = np.frombuffer(data, dtype="<f4", count=2*accessor["count"], offset=offset).reshape(-1,2)
    uv[0,0] += .125
    for key, value in (("min",uv.min(axis=0)),("max",uv.max(axis=0))):
        if key in accessor:
            accessor[key] = value.tolist()
    return encode(doc, bytes(data))


if __name__ == "__main__":
    print(json.dumps(dict(synthetic=True, identity=measure(gate.source_blob()),
                          blank=measure(blank_control()), shifted_uv=measure(shifted_uv_control())), indent=2, allow_nan=False))
