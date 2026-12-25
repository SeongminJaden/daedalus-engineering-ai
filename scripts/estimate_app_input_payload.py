"""Estimate hypothetical uncompressed APP input payloads without a GPU."""
import hashlib
import json
import struct
import zipfile

from scripts import audit_app_input_limits as limits


COMPONENT_BYTES = {5120: 1, 5121: 1, 5122: 2, 5123: 2, 5125: 4, 5126: 4}
WIDTH = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}


def mip_pixels(width, height):
    if width < 1 or height < 1:
        raise ValueError("Invalid image size")
    total = 0
    while True:
        total += width * height
        if width == height == 1:
            return total
        width, height = max(1, width // 2), max(1, height // 2)


def payload(doc, dimensions):
    accessors = set()
    meshes = set()

    def visit(index):
        node = doc["nodes"][index]
        if "mesh" in node:
            meshes.add(node["mesh"])
        for child in node.get("children", []):
            visit(child)

    for index in doc["scenes"][doc.get("scene", 0)]["nodes"]:
        visit(index)
    for mesh in meshes:
        for primitive in doc["meshes"][mesh]["primitives"]:
            if "extensions" in primitive:
                raise ValueError("Compressed primitives are unsupported")
            accessors.update(primitive["attributes"].values())
            if "indices" in primitive:
                accessors.add(primitive["indices"])
            for target in primitive.get("targets", []):
                accessors.update(target.values())
    packed = 0
    for index in accessors:
        a = doc["accessors"][index]
        packed += a["count"] * COMPONENT_BYTES[a["componentType"]] * WIDTH[a["type"]]
    textures = doc.get("textures", [])
    pixels = sum(mip_pixels(*dimensions[t["source"]]) for t in textures)
    return dict(unique_meshes=len(meshes), unique_accessors=len(accessors),
                packed_accessor_bytes=packed, rgba8_full_mip_bytes=4 * pixels,
                hypothetical_payload_bytes=packed + 4 * pixels)


def inspect(case, blob, include_limits=False):
    verified = limits.check(case, blob, "input")
    size, kind = struct.unpack_from("<II", blob, 12)
    if kind != 0x4E4F534A:
        raise ValueError("Missing first JSON chunk")
    doc = json.loads(blob[20:20 + size])
    result = dict(file=case["file"], sha256=hashlib.sha256(blob).hexdigest(),
                  **payload(doc, verified["image_dimensions"]))
    if include_limits:
        result["input_limits"] = dict(
            triangles=verified["triangles"], texture_pixels=verified["texture_pixels"],
            triangles_exclusive=limits.POLYGONS, texture_pixels_exclusive=limits.PIXELS,
            below_reference_limits=verified["below_reference_limits"])
    return result


def audit():
    rows = []
    with zipfile.ZipFile(limits.DATA / "app-workcell-001.zip") as archive:
        manifest = json.loads(archive.read("manifest.json"))
        rows.extend(inspect(c, archive.read(c["file"])) for c in manifest["cases"])
    stress = json.loads((limits.DATA / "app-stress-inputs-001.json").read_text())
    directory = limits.ROOT / "artifacts/beta/app_workcell_stress"
    for case in stress["cases"]:
        path = directory / case["file"]
        rows.append(inspect(case, path.read_bytes()) if path.is_file()
                    else dict(file=case["file"], status="bytes_unavailable"))
    return dict(schema="daedalus.app_payload_estimate.v1", cases=rows,
                scope="Hypothetical packed accessor payload plus RGBA8 full mip chains per texture entry; excludes runtime overhead")


if __name__ == "__main__":
    print(json.dumps(audit(), sort_keys=True, indent=2))
