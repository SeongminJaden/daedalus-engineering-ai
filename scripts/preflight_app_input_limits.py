"""Screen a binary glTF against GRENETA's published APP input limits."""
import argparse
import hashlib
import io
import json
from pathlib import Path

from PIL import Image

from scripts.prepare_animated_slide import parse

POLYGON_LIMIT = 100_000_000
PIXEL_LIMIT = 4_000_000_000


def accessor_count(doc, data, index, kind):
    a = doc["accessors"][index]
    component_bytes = {5121: 1, 5123: 2, 5125: 4, 5126: 4}
    width = {"SCALAR": 1, "VEC3": 3}[kind]
    allowed = (5121, 5123, 5125) if kind == "SCALAR" else (5126,)
    if a.get("type") != kind or "sparse" in a or a["componentType"] not in allowed:
        raise ValueError("Unsupported accessor")
    view = doc["bufferViews"][a["bufferView"]]
    size = width * component_bytes[a["componentType"]]
    count, offset = a["count"], a.get("byteOffset", 0)
    stride = view.get("byteStride", size)
    start = view.get("byteOffset", 0)
    if (type(count) is not int or count <= 0 or offset < 0 or stride < size or
            view.get("buffer", 0) != 0 or start < 0 or start + view["byteLength"] > len(data) or
            offset + (count-1)*stride + size > view["byteLength"]):
        raise ValueError("Accessor exceeds its buffer view")
    return count


def audit(blob):
    doc, data = parse(blob)
    if doc.get("extensionsUsed") or doc.get("extensionsRequired"):
        raise ValueError("Extension semantics require separate review")
    scene = doc["scenes"][doc.get("scene", 0)]
    meshes, materials = [], set()

    def visit(index, ancestors):
        if index in ancestors:
            raise ValueError("Scene graph cycle")
        node = doc["nodes"][index]
        if "mesh" in node:
            meshes.append(node["mesh"])
        for child in node.get("children", []):
            visit(child, ancestors | {index})

    for index in scene.get("nodes", []):
        visit(index, set())
    triangles = 0
    for index in meshes:
        for prim in doc["meshes"][index]["primitives"]:
            mode = prim.get("mode", 4)
            count = (accessor_count(doc, data, prim["indices"], "SCALAR") if "indices" in prim else
                     accessor_count(doc, data, prim["attributes"]["POSITION"], "VEC3"))
            if mode == 4 and count % 3 == 0:
                triangles += count // 3
            elif mode in (5, 6) and count >= 3:
                triangles += count - 2
            else:
                raise ValueError("Non-triangle or invalid primitive requires review")
            if "material" in prim:
                materials.add(prim["material"])

    sizes = []
    for image in doc.get("images", []):
        if "bufferView" not in image or "uri" in image:
            raise ValueError("Expected embedded images")
        view = doc["bufferViews"][image["bufferView"]]
        if view.get("buffer", 0) != 0:
            raise ValueError("External image buffer")
        start = view.get("byteOffset", 0)
        with Image.open(io.BytesIO(data[start:start+view["byteLength"]])) as im:
            sizes.append(dict(width=im.width, height=im.height, pixels=im.width*im.height))
    bindings = []
    for index in sorted(materials):
        mat = doc["materials"][index]
        pbr = mat.get("pbrMetallicRoughness", {})
        for slot, info in (("baseColor", pbr.get("baseColorTexture")),
                           ("metallicRoughness", pbr.get("metallicRoughnessTexture")),
                           ("normal", mat.get("normalTexture")),
                           ("occlusion", mat.get("occlusionTexture")),
                           ("emissive", mat.get("emissiveTexture"))):
            if info is not None:
                image = doc["textures"][info["index"]]["source"]
                if not 0 <= image < len(sizes):
                    raise ValueError("Invalid texture image")
                bindings.append(dict(material=index, slot=slot, image=image))
    used = sorted({b["image"] for b in bindings})
    all_pixels = sum(s["pixels"] for s in sizes)
    bound_pixels = sum(sizes[b["image"]]["pixels"] for b in bindings)
    # Report all interpretations because the guide does not specify deduplication.
    conservative_pixels = max(all_pixels, bound_pixels)
    return dict(schema="daedalus.app_input_limits.v1", sha256=hashlib.sha256(blob).hexdigest(),
                bytes=len(blob), mesh_instances=len(meshes), triangle_instances=triangles,
                image_sizes=sizes, used_image_indices=used, material_bindings=bindings,
                embedded_pixels=all_pixels, bound_slot_pixels=bound_pixels,
                conservative_pixels=conservative_pixels,
                polygon_limit_exclusive=POLYGON_LIMIT, pixel_limit_exclusive=PIXEL_LIMIT,
                within_conservative_limits=triangles < POLYGON_LIMIT and conservative_pixels < PIXEL_LIMIT,
                scope="Local triangle and texture count only. The guide's deduplication convention is "
                      "unspecified. Hardware, memory, license and service eligibility remain unverified.")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("file", type=Path)
    args = p.parse_args()
    print(json.dumps(audit(args.file.read_bytes()), indent=2, allow_nan=False))
