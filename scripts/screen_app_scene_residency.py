"""Estimate explicit scene buffer and decoded texture residency scenarios."""
import hashlib
import io
import json
from pathlib import Path
import zipfile

from PIL import Image

from scripts.prepare_animated_slide import parse

ARCHIVE = Path("docs/physical_ai/app-workcell-001.zip")
COMPONENT_BYTES = {5120: 1, 5121: 1, 5122: 2, 5123: 2, 5125: 4, 5126: 4}
WIDTH = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}


def mip_bytes(width, height):
    if width < 1 or height < 1:
        raise ValueError("Invalid texture size")
    total = 0
    while True:
        total += width*height*4
        if width == height == 1:
            return total
        width, height = max(1, width//2), max(1, height//2)


def measure(blob):
    doc, data = parse(blob)
    if doc.get("extensionsRequired") or any(b.get("uri") for b in doc.get("buffers", [])):
        raise ValueError("Required extensions and external buffers are unsupported")
    ids = set()
    for mesh in doc.get("meshes", []):
        for primitive in mesh["primitives"]:
            if "targets" in primitive or "extensions" in primitive:
                raise ValueError("Morphs and primitive extensions are unsupported")
            ids.update(primitive["attributes"].values())
            if "indices" in primitive:
                ids.add(primitive["indices"])
    geometry = 0
    for i in ids:
        ac = doc["accessors"][i]
        if "sparse" in ac or ac["type"] not in WIDTH or ac["componentType"] not in COMPONENT_BYTES:
            raise ValueError("Unsupported geometry accessor")
        geometry += ac["count"]*WIDTH[ac["type"]]*COMPONENT_BYTES[ac["componentType"]]
    textures = []
    for image in doc.get("images", []):
        if "uri" in image or "bufferView" not in image:
            raise ValueError("External image is unsupported")
        view = doc["bufferViews"][image["bufferView"]]
        start = view.get("byteOffset", 0)
        if view["buffer"] != 0 or start+view["byteLength"] > len(data):
            raise ValueError("Invalid image buffer view")
        with Image.open(io.BytesIO(data[start:start+view["byteLength"]])) as img:
            w, h = img.size
        textures.append(dict(width=w, height=h, rgba8_bytes=w*h*4, mip_rgba8_bytes=mip_bytes(w, h)))
    texture = sum(t["mip_rgba8_bytes"] for t in textures)
    return dict(glb_bytes=len(blob), unique_geometry_accessors=len(ids),
                packed_geometry_bytes=geometry, images=textures, mip_rgba8_bytes=texture,
                single_scene_bytes=geometry+texture, two_independent_copies_bytes=2*(geometry+texture))


def audit():
    rows = []
    with zipfile.ZipFile(ARCHIVE) as archive:
        for name in sorted(archive.namelist()):
            if not name.endswith(".glb"):
                continue
            blob = archive.read(name)
            rows.append(dict(name=name, sha256=hashlib.sha256(blob).hexdigest(), **measure(blob)))
    return dict(schema="daedalus.app_scene_residency.v1",
                archive_sha256=hashlib.sha256(ARCHIVE.read_bytes()).hexdigest(), rows=rows,
                scope="Scenario estimates for tightly packed unique geometry accessors and one RGBA8 "
                      "texture per embedded image with a full mip chain. Two independent copies model "
                      "simultaneous source and output residency. Driver allocation, compression, "
                      "scratch, render targets, acceleration structures and application overhead are unknown. "
                      "These figures do not establish APP GPU eligibility or measured VRAM use.")


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, allow_nan=False))
