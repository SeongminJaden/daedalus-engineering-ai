"""Inspect base-colour image and UV assignments in a GLB without decoding geometry."""

import argparse
import base64
import hashlib
import io
import json
from pathlib import Path
import struct

from PIL import Image


def _chunks(blob):
    if len(blob) < 20 or struct.unpack_from("<4sII", blob) != (b"glTF", 2, len(blob)):
        raise ValueError("Expected a complete glTF 2 binary")
    offset = 12
    document = binary = None
    while offset < len(blob):
        if offset + 8 > len(blob):
            raise ValueError("Truncated chunk header")
        size, kind = struct.unpack_from("<I4s", blob, offset)
        offset += 8
        end = offset + size
        if end > len(blob) or size % 4:
            raise ValueError("Invalid GLB chunk length")
        if offset == 20 and kind != b"JSON":
            raise ValueError("Expected a JSON chunk first")
        if kind == b"JSON":
            if document is not None:
                raise ValueError("Duplicate JSON chunk")
            document = json.loads(blob[offset:end])
        elif kind == b"BIN\0":
            if binary is not None:
                raise ValueError("Duplicate binary chunk")
            binary = memoryview(blob)[offset:end]
        offset = end
    if not isinstance(document, dict):
        raise ValueError("Expected a glTF document")
    return document, binary


def _item(doc, key, index):
    items = doc.get(key, [])
    if type(index) is not int or not 0 <= index < len(items):
        raise ValueError(f"Invalid {key} index {index!r}")
    return items[index]


def _resolution(doc, binary, image):
    if "uri" in image:
        header, _, payload = image["uri"].partition(",")
        if not header.startswith("data:") or not header.endswith(";base64"):
            return None
        data = base64.b64decode(payload, validate=True)
    else:
        view = _item(doc, "bufferViews", image["bufferView"])
        buffer = _item(doc, "buffers", view["buffer"])
        if "uri" in buffer:
            return None
        start, size = view.get("byteOffset", 0), view["byteLength"]
        if (binary is None or view["buffer"] != 0 or start < 0 or size <= 0
                or start + size > min(buffer["byteLength"], len(binary))):
            raise ValueError("Embedded image exceeds binary buffer")
        data = binary[start:start + size]
    with Image.open(io.BytesIO(data), formats=("PNG", "JPEG", "WEBP")) as decoded:
        return list(decoded.size)


def audit(blob: bytes) -> dict:
    """Count mesh primitives once per definition, including shared image references."""
    doc, binary = _chunks(blob)
    sizes = {}
    rows = []
    for mesh_index, mesh in enumerate(doc.get("meshes", [])):
        for index, primitive in enumerate(mesh["primitives"]):
            attrs = primitive["attributes"]
            draco = primitive.get("extensions", {}).get("KHR_draco_mesh_compression")
            row = dict(mesh=mesh_index, primitive=index, name=mesh.get("name"),
                       color_0="COLOR_0" in attrs, draco=draco is not None)
            rows.append(row)
            if "material" not in primitive:
                continue
            material = _item(doc, "materials", primitive["material"])
            info = material.get("pbrMetallicRoughness", {}).get("baseColorTexture")
            if info is None:
                continue
            transform = info.get("extensions", {}).get("KHR_texture_transform", {})
            channel = transform.get("texCoord", info.get("texCoord", 0))
            if type(channel) is not int or channel < 0:
                raise ValueError("Invalid texture coordinate set")
            uv = f"TEXCOORD_{channel}"
            texture = _item(doc, "textures", info["index"])
            image_id = texture.get("source")
            if image_id is not None:
                image = _item(doc, "images", image_id)
                if image_id not in sizes:
                    sizes[image_id] = _resolution(doc, binary, image)
            row.update(image=image_id, resolution_px=sizes.get(image_id),
                       uv=uv, uv_bound=uv in attrs)

    textured = [row for row in rows if "uv" in row]
    colors = sum(row["color_0"] for row in rows)
    return dict(sha256=hashlib.sha256(blob).hexdigest(), mesh_count=len(doc.get("meshes", [])),
                primitive_count=len(rows), draco_count=sum(row["draco"] for row in rows),
                color_0_count=colors, base_color_texture_count=len(textured),
                mixed_scene=bool(colors and textured),
                mixed_primitive_count=sum(row["color_0"] for row in textured),
                missing_uv_count=sum(not row["uv_bound"] for row in textured),
                one_pixel_count=sum(row["resolution_px"] == [1, 1] for row in textured),
                unresolved_count=sum(row["resolution_px"] is None for row in textured),
                primitives=rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    args = parser.parse_args()
    try:
        print(json.dumps(audit(args.input.read_bytes()), indent=2))
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
