"""Author a texture-bearing synthetic workcell bank with angular fiducials."""
import argparse
import hashlib
import io
import json
from pathlib import Path

import numpy as np
from PIL import Image

from scripts import plan_web_bushing_bank as bank
from scripts.prepare_animated_slide import encode, parse


def pattern():
    y, x = np.indices((128, 256))
    # Asymmetric angular ticks and axial bands encode orientation and depth.
    sector = x//16
    tick = ((x % 16 < 3) & (y < 24+5*(sector % 4)))
    band = ((y//16 + sector) % 2)*75
    rgb = np.stack((40+10*sector+tick*65, 50+band+((y % 32) < 3)*90,
                    45+(y//16)*22+tick*30), axis=-1)
    return Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8), "RGB")


def accessor(doc, data, index, component, kind, width, dtype):
    a = doc["accessors"][index]
    v = doc["bufferViews"][a["bufferView"]]
    if (a["componentType"] != component or a["type"] != kind or "sparse" in a
            or v["buffer"] != 0 or "byteStride" in v or a.get("byteOffset", 0) != 0):
        raise ValueError("Unsupported accessor")
    count = a["count"]*width
    size = count*np.dtype(dtype).itemsize
    start = v.get("byteOffset", 0)
    if size > v["byteLength"] or start+size > len(data):
        raise ValueError("Accessor exceeds buffer")
    return np.frombuffer(data, dtype=dtype, count=count, offset=start).reshape(-1, width).copy()


def cylindrical(positions):
    center = (positions.min(axis=0)+positions.max(axis=0))/2
    height = np.ptp(positions[:, 1])
    if height <= 1e-9:
        raise ValueError("Degenerate axial extent")
    delta = positions-center
    if np.any(np.linalg.norm(delta[:, [0, 2]], axis=1) < 1e-9):
        raise ValueError("Undefined angular coordinate")
    u = np.mod(np.arctan2(delta[:, 2], delta[:, 0])/(2*np.pi), 1)
    v = (positions[:, 1]-positions[:, 1].min())/height
    return np.column_stack((u, v))


def seam_split(positions, faces):
    uv = cylindrical(positions)
    vertices, coords = positions.tolist(), uv.tolist()
    duplicates = {}
    out = faces.copy()
    for i, face in enumerate(faces):
        us = uv[face, 0]
        if np.ptp(us) <= .5:
            continue
        for j, vertex in enumerate(face):
            if uv[vertex, 0] < .5:
                if vertex not in duplicates:
                    duplicates[vertex] = len(vertices)
                    vertices.append(positions[vertex].tolist())
                    coords.append([float(uv[vertex, 0]+1), float(uv[vertex, 1])])
                out[i, j] = duplicates[vertex]
    return np.asarray(vertices, "<f4"), np.asarray(coords, "<f4"), out.astype("<u4")


def build(base):
    doc, binary = parse(base)
    if len(doc["buffers"]) != 1 or doc["buffers"][0].get("uri") or doc.get("extensionsUsed"):
        raise ValueError("Unsupported GLB")
    raw = bytearray(binary)

    def view(data):
        raw.extend(bytes(-len(raw) % 4))
        index = len(doc["bufferViews"])
        doc["bufferViews"].append(dict(buffer=0, byteOffset=len(raw), byteLength=len(data)))
        raw.extend(data)
        return index

    def append(array, component, kind):
        index = len(doc["accessors"])
        doc["accessors"].append(dict(bufferView=view(array.tobytes()), componentType=component,
                                     count=len(array), type=kind, min=array.reshape(len(array), -1).min(axis=0).tolist(),
                                     max=array.reshape(len(array), -1).max(axis=0).tolist()))
        return index

    png = io.BytesIO()
    pattern().save(png, format="PNG", optimize=False)
    image_index = len(doc.setdefault("images", []))
    doc["images"].append(dict(bufferView=view(png.getvalue()), mimeType="image/png", name="synthetic-angular-ticks"))
    sampler = len(doc.setdefault("samplers", []))
    doc["samplers"].append(dict(magFilter=9729, minFilter=9987, wrapS=10497, wrapT=33071))
    texture = len(doc.setdefault("textures", []))
    doc["textures"].append(dict(source=image_index, sampler=sampler))
    material = len(doc.setdefault("materials", []))
    doc["materials"].append(dict(name="synthetic-angular-fiducials", pbrMetallicRoughness=dict(
        baseColorTexture=dict(index=texture), metallicFactor=0., roughnessFactor=1.)))
    for name in bank.NAMES[:12]:
        node, = [n for n in doc["nodes"] if n.get("name") == name]
        if any(k in node for k in ("matrix", "translation", "rotation", "scale", "children")):
            raise ValueError("Expected identity leaf bushing")
        mesh = doc["meshes"][node["mesh"]]
        primitive, = mesh["primitives"]
        attrs = primitive["attributes"]
        if set(attrs) != {"POSITION", "COLOR_0"} or primitive.get("mode", 4) != 4:
            raise ValueError("Unexpected bushing primitive")
        # Original accessors are read from the original binary, before appended views.
        p = accessor(doc, binary, attrs["POSITION"], 5126, "VEC3", 3, "<f4")
        f = accessor(doc, binary, primitive["indices"], 5125, "SCALAR", 1, "<u4").reshape(-1, 3)
        if f.max() >= len(p):
            raise ValueError("Invalid face index")
        p, uv, f = seam_split(p, f)
        primitive["attributes"] = dict(POSITION=append(p, 5126, "VEC3"), TEXCOORD_0=append(uv, 5126, "VEC2"))
        primitive["indices"] = append(f.reshape(-1), 5125, "SCALAR")
        primitive["material"] = material
    doc["buffers"][0]["byteLength"] = len(raw)
    return encode(doc, bytes(raw))


def digest(blob):
    return hashlib.sha256(blob).hexdigest()


def inspect(base, textured):
    a, ab = parse(base)
    b, bb = parse(textured)
    rows = []
    for name in bank.NAMES[:12]:
        na, = [n for n in a["nodes"] if n.get("name") == name]
        nb, = [n for n in b["nodes"] if n.get("name") == name]
        pa, = a["meshes"][na["mesh"]]["primitives"]
        pb, = b["meshes"][nb["mesh"]]["primitives"]
        p0 = accessor(a, ab, pa["attributes"]["POSITION"], 5126, "VEC3", 3, "<f4")
        f0 = accessor(a, ab, pa["indices"], 5125, "SCALAR", 1, "<u4").reshape(-1, 3)
        p1 = accessor(b, bb, pb["attributes"]["POSITION"], 5126, "VEC3", 3, "<f4")
        f1 = accessor(b, bb, pb["indices"], 5125, "SCALAR", 1, "<u4").reshape(-1, 3)
        uv = accessor(b, bb, pb["attributes"]["TEXCOORD_0"], 5126, "VEC2", 2, "<f4")
        if not np.array_equal(p0[f0], p1[f1]):
            raise ValueError("Triangle geometry changed")
        expected = cylindrical(p0)[f0]
        actual = uv[f1]
        u_error = abs((actual[:, :, 0]-expected[:, :, 0]+.5) % 1-.5)
        v_error = abs(actual[:, :, 1]-expected[:, :, 1])
        seam_span = np.ptp(actual[:, :, 0], axis=1)
        rows.append(dict(node=name, triangles=len(f0), duplicated_vertices=len(p1)-len(p0),
                         max_circular_u_error=float(u_error.max()), max_v_error=float(v_error.max()),
                         max_triangle_u_span=float(seam_span.max())))
    return rows


def verify_binding(base, textured):
    a, ab = parse(base)
    b, bb = parse(textured)
    if (a["nodes"] != b["nodes"] or a["animations"] != b["animations"] or not bb.startswith(ab)
            or any(a[k] != b[k][:len(a[k])] for k in ("materials", "textures", "images"))):
        raise ValueError("Unrelated scene or animation data changed")
    target = {n["mesh"] for n in a["nodes"] if n.get("name") in bank.NAMES[:12]}
    if any(x != y for i,(x,y) in enumerate(zip(a["meshes"], b["meshes"], strict=True)) if i not in target):
        raise ValueError("Unrelated mesh changed")
    for index in target:
        primitive, = b["meshes"][index]["primitives"]
        material = b["materials"][primitive["material"]]
        texture = b["textures"][material["pbrMetallicRoughness"]["baseColorTexture"]["index"]]
        sampler = b["samplers"][texture["sampler"]]
        image = b["images"][texture["source"]]
        view = b["bufferViews"][image["bufferView"]]
        start = view.get("byteOffset", 0)
        with Image.open(io.BytesIO(bb[start:start+view["byteLength"]])) as decoded:
            if decoded.convert("RGB").tobytes() != pattern().tobytes():
                raise ValueError("Texture pixel data changed")
        if ("TEXCOORD_0" not in primitive["attributes"] or sampler["wrapS"] != 10497
                or sampler["wrapT"] != 33071):
            raise ValueError("Unexpected texture binding")
    return dict(target_meshes=len(target), image_rgb_sha256=digest(pattern().tobytes()),
                unrelated_scene_preserved=True)


def audit():
    source, manifest = bank.choose.export.candidate()
    base = bank.build(source, 12)
    textured = build(base)
    rows = inspect(base, textured)
    binding = verify_binding(base, textured)
    passes = all(r["max_circular_u_error"] < 1e-6 and r["max_v_error"] < 1e-6
                 and r["max_triangle_u_span"] <= .5 for r in rows)
    return dict(schema="daedalus.web_textured_bank.v1", source_sha256=manifest["glb_sha256"],
                bank_sha256=digest(base), textured_sha256=digest(textured), bank_bytes=len(base),
                textured_bytes=len(textured), texture_dimensions=list(pattern().size),
                binding=binding, nodes=rows, uv_screen_pass=passes,
                scope="Synthetic angular and axial texture coordinates on twelve bushings. "
                      "Triangle positions are exact. UV seam continuity is checked modulo one. "
                      "No rendered detector, compression service or WEB result is measured.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, help="Write one local GLB to a new file")
    args = parser.parse_args()
    report = audit()
    if args.output:
        if not report["uv_screen_pass"]:
            raise ValueError("UV screen failed")
        source, _ = bank.choose.export.candidate()
        blob = build(bank.build(source, 12))
        if digest(blob) != report["textured_sha256"]:
            raise ValueError("Candidate identity changed")
        with args.output.open("xb") as file:
            file.write(blob)
    print(json.dumps(report, indent=2, allow_nan=False))
