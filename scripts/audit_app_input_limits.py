"""Audit local synthetic GLB inputs against the published desktop reference limits."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import struct
import zipfile

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "docs/physical_ai"
POLYGONS = 100_000_000
PIXELS = 4_000_000_000


def inspect_glb(blob):
    if len(blob) < 20:
        raise ValueError("Truncated GLB")
    magic, version, length = struct.unpack_from("<4sII", blob)
    if magic != b"glTF" or version != 2 or length != len(blob):
        raise ValueError("Invalid GLB header")
    chunks = {}
    offset = 12
    while offset < length:
        if offset + 8 > length:
            raise ValueError("Truncated chunk header")
        size, kind = struct.unpack_from("<II", blob, offset)
        offset += 8
        if size % 4 or offset + size > length or kind in chunks:
            raise ValueError("Invalid GLB chunk")
        chunks[kind] = memoryview(blob)[offset:offset + size]
        offset += size
    doc = json.loads(bytes(chunks[0x4E4F534A]))
    binary = chunks.get(0x004E4942, memoryview(b""))
    triangles = 0
    seen = set()

    def visit(index):
        nonlocal triangles
        if index in seen:
            raise ValueError("Repeated or cyclic scene node")
        seen.add(index)
        node = doc["nodes"][index]
        if "mesh" in node:
            for primitive in doc["meshes"][node["mesh"]]["primitives"]:
                if primitive.get("mode", 4) != 4 or "extensions" in primitive:
                    raise ValueError("Only uncompressed triangle primitives are supported")
                accessor = primitive.get("indices", primitive["attributes"]["POSITION"])
                count = doc["accessors"][accessor]["count"]
                if count % 3:
                    raise ValueError("Incomplete triangle")
                triangles += count // 3
        for child in node.get("children", []):
            visit(child)

    for index in doc["scenes"][doc.get("scene", 0)]["nodes"]:
        visit(index)
    images = []
    for image in doc.get("images", []):
        if "bufferView" not in image:
            raise ValueError("External images are unsupported")
        view = doc["bufferViews"][image["bufferView"]]
        start, size = view.get("byteOffset", 0), view["byteLength"]
        if view.get("buffer", 0) != 0 or start + size > len(binary):
            raise ValueError("Image buffer out of range")
        with Image.open(io.BytesIO(binary[start:start + size])) as decoded:
            images.append(decoded.size)
    textures = doc.get("textures", [])
    if any("source" not in texture for texture in textures):
        raise ValueError("Unsupported texture source")
    pixels = sum(images[t["source"]][0] * images[t["source"]][1] for t in textures)
    return dict(triangles=triangles, texture_pixels=pixels, image_dimensions=images,
                texture_count=len(textures), scene_nodes=len(seen),
                below_reference_limits=triangles < POLYGONS and pixels < PIXELS)


def audit(stress_dir):
    rows = []
    with zipfile.ZipFile(DATA / "app-workcell-001.zip") as archive:
        manifest = json.loads(archive.read("manifest.json"))
        for case in manifest["cases"]:
            rows.append(check(case, archive.read(case["file"]), "workcell"))
    manifest = json.loads((DATA / "app-stress-inputs-001.json").read_text())
    for case in manifest["cases"]:
        path = stress_dir / case["file"]
        if path.is_file():
            rows.append(check(case, path.read_bytes(), "stress"))
        else:
            rows.append(dict(file=case["file"], family="stress", status="bytes_unavailable"))
    return dict(schema="daedalus.app_input_limits.v1",
                limits=dict(triangles_exclusive=POLYGONS, texture_pixels_exclusive=PIXELS),
                scope="Local input screening only; texture pixels counted per glTF texture entry",
                cases=rows)


def check(case, blob, family):
    sha = hashlib.sha256(blob).hexdigest()
    if sha != case["sha256"] or len(blob) != case["bytes"]:
        raise ValueError(f"Source identity mismatch: {case['file']}")
    result = inspect_glb(blob)
    if result["triangles"] != case["triangles"]:
        raise ValueError(f"Triangle count mismatch: {case['file']}")
    return dict(file=case["file"], family=family, status="verified", sha256=sha,
                bytes=len(blob), **result)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stress-dir", type=Path, default=ROOT / "artifacts/beta/app_workcell_stress")
    args = parser.parse_args()
    print(json.dumps(audit(args.stress_dir), sort_keys=True, indent=2))
