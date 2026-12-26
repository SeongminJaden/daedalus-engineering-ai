"""Compare a local GLB with the pinned masked-bushing camera source."""
import argparse
from collections import Counter
import hashlib
import io
import json
from pathlib import Path
import struct

import numpy as np
from PIL import Image, ImageDraw
import trimesh

from scripts import screen_web_mask_camera as camera
from scripts.audit_workcell_topology import topology
from scripts.prepare_animated_slide import encode, parse

MAX_BYTES = 256 * 1024 * 1024


def accessor(doc, data, index, kind, components):
    a = doc["accessors"][index]
    if a["type"] != kind or a["componentType"] not in components or "sparse" in a:
        raise ValueError("Unsupported accessor")
    view = doc["bufferViews"][a["bufferView"]]
    dtype, width = np.dtype(components[a["componentType"]]), {"SCALAR": 1, "VEC2": 2, "VEC3": 3}[kind]
    count, offset = a["count"], a.get("byteOffset", 0)
    stride = view.get("byteStride", dtype.itemsize*width)
    end = offset+(count-1)*stride+width*dtype.itemsize
    if (view["buffer"] != 0 or count < 1 or offset < 0 or stride < width*dtype.itemsize
            or end > view["byteLength"] or view.get("byteOffset", 0)+end > len(data)):
        raise ValueError("Accessor exceeds its buffer view")
    arr = np.ndarray((count, width), dtype=dtype, buffer=data,
                     offset=view.get("byteOffset", 0)+offset, strides=(stride, dtype.itemsize)).copy()
    if a.get("normalized", False):
        if dtype.kind != "u":
            raise ValueError("Unsupported normalized accessor")
        arr = arr.astype(float)/np.iinfo(dtype).max
    return arr


def surface(blob):
    if len(blob) > MAX_BYTES:
        raise ValueError("GLB exceeds local size budget")
    doc, data = parse(blob)
    nodes = [(i,n) for i,n in enumerate(doc["nodes"]) if n.get("name") == camera.mask.NAME]
    if len(nodes) != 1:
        raise ValueError("Target name missing or ambiguous")
    index, node = nodes[0]
    roots = doc["scenes"][doc.get("scene", 0)]["nodes"]
    if (index not in roots or any(index in n.get("children", []) for n in doc["nodes"])
            or any(k in node for k in ("matrix", "rotation", "scale", "skin", "weights"))
            or any(c["target"].get("node") == index for a in doc.get("animations", []) for c in a["channels"])):
        raise ValueError("Only static translated root targets are supported")
    primitive, = doc["meshes"][node["mesh"]]["primitives"]
    if primitive.get("mode", 4) != 4 or "targets" in primitive:
        raise ValueError("Only static triangle primitives are supported")
    attrs = primitive["attributes"]
    p = accessor(doc, data, attrs["POSITION"], "VEC3", {5126:"<f4"}).astype(float)
    p += np.asarray(node.get("translation", [0.,0.,0.]), float)
    f = accessor(doc, data, primitive["indices"], "SCALAR", {5123:"<u2",5125:"<u4"}).reshape(-1)
    if len(f) % 3 or f.max() >= len(p) or len(f)//3 > 20000:
        raise ValueError("Invalid or oversized triangle index")
    f = f.reshape(-1, 3)
    material = doc["materials"][primitive["material"]]
    mode = material.get("alphaMode", "OPAQUE")
    if mode not in ("OPAQUE", "MASK") or not material.get("doubleSided", False):
        raise ValueError("Only double-sided OPAQUE or MASK materials are supported")
    pbr = material.get("pbrMetallicRoughness", {})
    factor = pbr.get("baseColorFactor", [1,1,1,1])[3]
    cutoff = material.get("alphaCutoff", .5)
    tex = pbr.get("baseColorTexture")
    if tex is None:
        uv = np.zeros((len(p), 2))
        alpha = np.full((1,1), 255)
    else:
        if tex.get("texCoord", 0) != 0 or tex.get("extensions"):
            raise ValueError("Unsupported texture coordinate mapping")
        uv = accessor(doc, data, attrs["TEXCOORD_0"], "VEC2",
                      {5126:"<f4",5121:"u1",5123:"<u2"}).astype(float)
        texture = doc["textures"][tex["index"]]
        sampler = doc.get("samplers", [])[texture["sampler"]] if "sampler" in texture else {}
        if sampler.get("wrapS", 10497) != 10497 or sampler.get("wrapT", 10497) != 10497:
            raise ValueError("Only repeating textures are supported")
        image = doc["images"][texture["source"]]
        if "bufferView" not in image:
            raise ValueError("Only embedded images are supported")
        view = doc["bufferViews"][image["bufferView"]]
        offset = view.get("byteOffset", 0)
        if view["buffer"] != 0 or offset+view["byteLength"] > len(data):
            raise ValueError("Image exceeds buffer")
        with Image.open(io.BytesIO(data[offset:offset+view["byteLength"]])) as im:
            if im.width*im.height > 16_000_000:
                raise ValueError("Texture exceeds local size budget")
            alpha = np.array(im.convert("RGBA").getchannel("A"))
    if mode == "OPAQUE":
        alpha, factor, cutoff = np.full((1,1), 255), 1., .5
    if len(uv) != len(p):
        raise ValueError("Mismatched vertex attributes")
    return p[f], uv[f], alpha, cutoff, factor


def ray_states(reference, candidate):
    a, au, aa, ac, af = surface(reference)
    b, bu, ba, bc, bf = surface(candidate)
    states = {}
    grid = (np.arange(32)+.5)/32
    for name, axis in (("axial",1), ("side",0)):
        projected = a[:, :, [i for i in range(3) if i != axis]]
        low, high = projected.min(axis=(0,1)), projected.max(axis=(0,1))
        rays = np.array([low+(high-low)*[x,y] for x in grid for y in grid])
        _, before = camera.trace(a, au, aa, rays, ac, axis, af, True)
        _, after = camera.trace(b, bu, ba, rays, bc, axis, bf, True)
        states[name] = before, after
    return states


def geometry_screen(reference, candidate):
    a, *_ = surface(reference)
    b, *_ = surface(candidate)
    def inspect(triangles):
        vertices = triangles.reshape(-1, 3)
        faces = np.arange(len(vertices)).reshape(-1, 3)
        return topology(trimesh.Trimesh(vertices=vertices, faces=faces, process=False))
    return dict(source=inspect(a), candidate=inspect(b),
                ordered_corner_max_displacement_mm=float(np.linalg.norm(a-b, axis=2).max()*1000)
                if a.shape == b.shape else None,
                correspondence_note="Ordered corners only. Reordering or remeshing invalidates displacement correspondence.")


def compare(candidate):
    reference = camera.source_blob()
    views, changes = {}, {}
    for name, (before, after) in ray_states(reference, candidate).items():
        pairs = list(zip(before, after, strict=True))
        views[name] = dict(sorted(Counter(x+"_to_"+y for x,y in pairs).items()))
        changed = [(i//32, i%32) for i,(x,y) in enumerate(pairs) if x != y]
        changes[name] = dict(changed_rays=len(changed), total_rays=len(pairs),
                             grid_bounds_xy=([list(map(min, zip(*changed))), list(map(max, zip(*changed)))]
                                             if changed else None))
    return dict(schema="daedalus.web_mask_camera_return.v1", status="measured",
                source_sha256=hashlib.sha256(reference).hexdigest(),
                candidate_sha256=hashlib.sha256(candidate).hexdigest(), views=views, changes=changes,
                geometry=geometry_screen(reference, candidate),
                scope="Fixed source-local orthographic rays on one named double-sided static target. "
                      "Other scene objects, shading and service provenance are not verified.")


def review(candidate):
    try:
        return compare(candidate)
    except (ValueError, KeyError, IndexError, TypeError, struct.error, OSError) as exc:
        return dict(schema="daedalus.web_mask_camera_return.v1", status="unresolved",
                    candidate_sha256=hashlib.sha256(candidate).hexdigest(), reason=str(exc), views={})


def opaque_control():
    reference = camera.source_blob()
    doc, data = parse(reference)
    node, = [n for n in doc["nodes"] if n.get("name") == camera.mask.NAME]
    primitive, = doc["meshes"][node["mesh"]]["primitives"]
    doc["materials"][primitive["material"]]["alphaMode"] = "OPAQUE"
    return reference, encode(doc, data)


def controls():
    reference, opaque = opaque_control()
    doc, data = parse(reference)
    node, = [n for n in doc["nodes"] if n.get("name") == camera.mask.NAME]
    translation = np.asarray(node.get("translation", [0., 0., 0.]), float)
    node["translation"] = (translation+[.003, 0., 0.]).tolist()
    shifted = encode(doc, data)
    return dict(schema="daedalus.web_mask_camera_controls.v1", identity=review(reference),
                opaque=review(opaque), shifted_3mm=review(shifted), service_result=False)


def preview(path, candidate=None):
    reference, opaque = opaque_control()
    states = ray_states(reference, opaque if candidate is None else candidate)
    colors = {"blocked": (38, 65, 91), "through_mask": (239, 171, 54),
              "outside_geometry": (222, 229, 234), "changed": (193, 48, 61)}
    canvas = Image.new("RGB", (554, 448), "white")
    draw = ImageDraw.Draw(canvas)
    draw.text((12, 8), "Synthetic orthographic ray states | not a rendered image", fill="black")
    for row, (view, (before, after)) in enumerate(states.items()):
        y = 49+row*181
        for col, (title, values) in enumerate((("Source", before), ("Candidate", after),
                                                ("Changed rays", ["changed" if a != b else "outside_geometry"
                                                                  for a,b in zip(before, after, strict=True)]))):
            x = 12+col*181
            draw.text((x, y-17), view+" / "+title, fill="black")
            # Ray order is x-major, with the second projected coordinate increasing upward.
            pixels = np.array([colors[v] for v in values], dtype=np.uint8).reshape(32,32,3)
            tile = Image.fromarray(pixels.transpose(1,0,2)[::-1]).resize((160,160), Image.Resampling.NEAREST)
            canvas.paste(tile, (x,y))
    for i, key in enumerate(("blocked", "through_mask", "outside_geometry", "changed")):
        x = (12, 122, 254, 418)[i]
        draw.rectangle((x, 421, x+11, 432), fill=colors[key])
        draw.text((x+16, 420), key.replace("_", " "), fill="black")
    with path.open("xb") as stream:
        canvas.save(stream, format="PNG")
    return dict(path=str(path), sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                service_result=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate", type=Path, nargs="?", help="Local candidate GLB; omit for synthetic controls")
    parser.add_argument("--preview", type=Path, help="Write a new ray-state PNG")
    args = parser.parse_args()
    if args.candidate and args.candidate.stat().st_size > MAX_BYTES:
        parser.error("GLB exceeds local size budget")
    candidate = args.candidate.read_bytes() if args.candidate else None
    result = preview(args.preview, candidate) if args.preview else review(candidate) if candidate is not None else controls()
    print(json.dumps(result, indent=2, allow_nan=False))
