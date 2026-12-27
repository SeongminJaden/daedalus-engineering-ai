"""Author and audit packed material channels on synthetic workcell bushings."""
import argparse
import hashlib
import io
import json
import struct
from pathlib import Path

import numpy as np
from PIL import Image

from scripts import prepare_web_textured_bank as texture
from scripts.prepare_animated_slide import encode, parse


def digest(blob):
    return hashlib.sha256(blob).hexdigest()


def png_bytes(rgb):
    out = io.BytesIO()
    Image.fromarray(np.asarray(rgb, dtype=np.uint8), "RGB").save(out, format="PNG")
    return out.getvalue()


def pattern():
    y, x = np.indices((128, 256))
    # Independent spatial patterns distinguish channel swaps from uniform factors.
    return np.stack((70 + 150*(y//16 % 2),
                     35 + 180*(x//32 % 2),
                     25 + 200*((x//16 + y//32) % 2)), axis=-1).astype(np.uint8)


def replace_image(blob, image_index, rgb):
    doc, binary = parse(blob)
    raw = bytearray(binary)
    raw.extend(bytes(-len(raw) % 4))
    payload = png_bytes(rgb)
    view = len(doc["bufferViews"])
    doc["bufferViews"].append(dict(buffer=0, byteOffset=len(raw), byteLength=len(payload)))
    raw.extend(payload)
    doc["images"][image_index].update(bufferView=view, mimeType="image/png")
    doc["buffers"][0]["byteLength"] = len(raw)
    return encode(doc, bytes(raw))


def build():
    source, manifest = texture.bank.choose.export.candidate()
    base = texture.build(texture.bank.build(source, 12))
    doc, binary = parse(base)
    raw = bytearray(binary)
    raw.extend(bytes(-len(raw) % 4))
    payload = png_bytes(pattern())
    view = len(doc["bufferViews"])
    doc["bufferViews"].append(dict(buffer=0, byteOffset=len(raw), byteLength=len(payload)))
    raw.extend(payload)
    image = len(doc["images"])
    doc["images"].append(dict(bufferView=view, mimeType="image/png", name="synthetic-occlusion-roughness-metallic"))
    sampler = len(doc["samplers"])
    doc["samplers"].append(dict(magFilter=9729, minFilter=9987, wrapS=10497, wrapT=33071))
    tex = len(doc["textures"])
    doc["textures"].append(dict(source=image, sampler=sampler))
    material = len(doc["materials"])
    doc["materials"].append(dict(name="synthetic-packed-material",
        pbrMetallicRoughness=dict(metallicRoughnessTexture=dict(index=tex),
                                   metallicFactor=1., roughnessFactor=1.),
        occlusionTexture=dict(index=tex, strength=.8)))
    for name in texture.bank.NAMES[:12]:
        node, = [n for n in doc["nodes"] if n.get("name") == name]
        prim, = doc["meshes"][node["mesh"]]["primitives"]
        prim["material"] = material
    doc["buffers"][0]["byteLength"] = len(raw)
    return encode(doc, bytes(raw)), manifest["glb_sha256"]


def binding(doc, binary, name):
    node, = [n for n in doc["nodes"] if n.get("name") == name]
    node_index = doc["nodes"].index(node)
    if (node_index not in doc["scenes"][doc.get("scene", 0)]["nodes"]
            or any(k in node for k in ("matrix", "translation", "rotation", "scale", "children"))):
        raise ValueError("Expected an identity scene-root leaf")
    prim, = doc["meshes"][node["mesh"]]["primitives"]
    attrs = prim["attributes"]
    mat = doc["materials"][prim["material"]] if "material" in prim else {}
    pbr = mat.get("pbrMetallicRoughness", {})
    has_maps = "metallicRoughnessTexture" in pbr or "occlusionTexture" in mat
    if "TEXCOORD_0" not in attrs and has_maps:
        raise ValueError("Missing UV coordinates for material maps")
    acc = texture.accessor
    pos = acc(doc, binary, attrs["POSITION"], 5126, "VEC3", 3, "<f4")
    uv = acc(doc, binary, attrs["TEXCOORD_0"], 5126, "VEC2", 2, "<f4") if "TEXCOORD_0" in attrs else None
    component = doc["accessors"][prim["indices"]]["componentType"]
    types = {5121: "u1", 5123: "<u2", 5125: "<u4"}
    if component not in types or prim.get("mode", 4) != 4:
        raise ValueError("Expected indexed triangles")
    faces = acc(doc, binary, prim["indices"], component, "SCALAR", 1, types[component]).reshape(-1, 3)
    if faces.max() >= len(pos) or (uv is not None and len(uv) != len(pos)):
        raise ValueError("Invalid triangle attributes")

    def image(info):
        if info.get("texCoord", 0) != 0 or info.get("extensions"):
            raise ValueError("Unsupported texture coordinate binding")
        tex = doc["textures"][info["index"]]
        samp = doc["samplers"][tex["sampler"]]
        if samp.get("wrapS", 10497) != 10497 or samp.get("wrapT", 10497) != 33071:
            raise ValueError("Unsupported texture wrapping")
        img = doc["images"][tex["source"]]
        v = doc["bufferViews"][img["bufferView"]]
        start = v.get("byteOffset", 0)
        with Image.open(io.BytesIO(binary[start:start+v["byteLength"]])) as im:
            return np.asarray(im.convert("RGB")).copy()

    mr = image(pbr["metallicRoughnessTexture"]) if "metallicRoughnessTexture" in pbr else None
    occ = image(mat["occlusionTexture"]) if "occlusionTexture" in mat else None
    factors = (pbr.get("roughnessFactor", 1.), pbr.get("metallicFactor", 1.),
               mat.get("occlusionTexture", {}).get("strength", 1.))
    if not all(np.isfinite(x) and 0 <= x <= 1 for x in factors):
        raise ValueError("Invalid material factors")
    return pos[faces], uv[faces] if uv is not None else None, mr, occ, factors


def sample(uv, mr, occ, factors):
    # Nearest texel diagnostic at registered barycentric UVs.
    def pixels(image):
        if image is None:
            return np.ones((len(uv), 3))
        h, w = image.shape[:2]
        x = np.floor(np.mod(uv[:, 0], 1.)*w).astype(int) % w
        y = np.minimum(np.floor(np.clip(uv[:, 1], 0., 1.)*h).astype(int), h-1)
        return image[y, x].astype(float)/255.
    a, b = pixels(mr), pixels(occ)
    rough, metal, strength = factors
    return np.column_stack((a[:, 1]*rough, a[:, 2]*metal, 1.+strength*(b[:, 0]-1.)))


def canonical_triangles(pos, uv):
    """Canonicalize triangle order and cyclic corner order while retaining winding."""
    if pos.shape != (len(uv), 3, 3) or uv.shape[1:] != (3, 2):
        raise ValueError("Invalid triangle attributes")
    corners = np.concatenate((pos, uv), axis=2)
    if not np.isfinite(corners).all():
        raise ValueError("Nonfinite triangle attributes")
    first = np.lexsort(tuple(corners[:, :, i] for i in reversed(range(5))), axis=1)[:, 0]
    order = (first[:, None] + np.arange(3)) % 3
    rotated = np.take_along_axis(corners, order[:, :, None], axis=1)
    flat = rotated.reshape(len(rotated), 15)
    return rotated[np.lexsort(tuple(flat[:, i] for i in reversed(range(15))))]


def compare(source, candidate, *, per_node=False):
    a, ab = parse(source)
    b, bb = parse(candidate)
    weights = np.array([[.6, .2, .2], [.2, .6, .2], [.2, .2, .6]])
    totals = np.zeros(3)
    maxima = np.zeros(3)
    changed, count = np.zeros(3, dtype=np.int64), 0
    nodes = {}
    for name in texture.bank.NAMES[:12]:
        pa, ua, ma, oa, fa = binding(a, ab, name)
        pb, ub, mb, ob, fb = binding(b, bb, name)
        if ua is None:
            raise ValueError("Source requires UV coordinates")
        # A map-free candidate may omit UVs. Match geometry alone in that case.
        ca, cb = (np.zeros_like(ua), np.zeros((*pb.shape[:2], 2))) if ub is None else (ua, ub)
        if not np.array_equal(pa, pb) or not np.array_equal(ca, cb):
            if not np.array_equal(canonical_triangles(pa, ca), canonical_triangles(pb, cb)):
                raise ValueError("Geometry or UV correspondence changed")
        uv = np.einsum("ij,njk->nik", weights, ua).reshape(-1, 2)
        delta = np.abs(sample(uv, ma, oa, fa)-sample(uv, mb, ob, fb))
        totals += delta.sum(axis=0)
        maxima = np.maximum(maxima, delta.max(axis=0))
        changed += (delta > 1/255+1e-12).sum(axis=0)
        count += len(delta)
        if per_node:
            nodes[name] = dict(samples=len(delta), mean_absolute_error=delta.mean(axis=0).tolist(),
                               max_absolute_error=delta.max(axis=0).tolist(),
                               changed_samples=(delta > 1/255+1e-12).sum(axis=0).tolist())
    result = dict(samples=count, mean_absolute_error=(totals/count).tolist(),
                  max_absolute_error=maxima.tolist(), changed_samples=changed.tolist())
    if per_node:
        result["nodes"] = nodes
    return result


def audit():
    source, parent = build()
    doc, _ = parse(source)
    material = doc["materials"][-1]
    index = material["pbrMetallicRoughness"]["metallicRoughnessTexture"]["index"]
    image = doc["textures"][index]["source"]
    swapped = replace_image(source, image, pattern()[:, :, [0, 2, 1]])
    no_occ_doc, binary = parse(source)
    del no_occ_doc["materials"][-1]["occlusionTexture"]
    no_occ = encode(no_occ_doc, binary)
    rows = []
    for name, blob in (("identity", source), ("swap_rough_metal", swapped), ("remove_occlusion", no_occ)):
        rows.append(dict(control=name, sha256=digest(blob), bytes=len(blob), **compare(source, blob)))
    return dict(schema="daedalus.workcell_packed_material.v1", parent_sha256=parent,
                source_sha256=digest(source), channels=["roughness", "metalness", "occlusion"],
                rows=rows, scope="Synthetic source and authored fault controls. Nearest texel samples at "
                "three barycentric positions per triangle; no rendered lighting or optimizer output.")


def plan():
    from scripts.beta_input_index import archived_scene_matches, web_sources
    source, parent = build()
    history = web_sources()
    return dict(schema="daedalus.workcell_packed_material_plan.v1",
                parent_sha256=parent, source_sha256=digest(source), bytes=len(source),
                exact_matching_jobs=sorted(j for j, h in history.items() if h == digest(source)),
                archived_scene_check=archived_scene_matches(source, history),
                live_jobs_verified=False, quote_verified=False, submission_authorized=False,
                scope="Historical input screening only. Live novelty, pricing and compatibility remain unverified.")


def review(candidate):
    source, _ = build()
    try:
        metrics = compare(source, candidate, per_node=True)
    except (ValueError, KeyError, IndexError, TypeError, OSError, struct.error) as exc:
        return dict(status="unresolved", source_sha256=digest(source),
                    candidate_sha256=digest(candidate), reason=str(exc))
    return dict(status="measured", source_sha256=digest(source), candidate_sha256=digest(candidate),
                channels=["roughness", "metalness", "occlusion"], **metrics,
                scope="Exact geometry and UV correspondence required. Triangle and cyclic corner order may differ. "
                      "Nearest texel samples only.")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    options = p.add_mutually_exclusive_group()
    options.add_argument("--output", type=Path, help="Write the one synthetic source without overwriting")
    options.add_argument("--candidate", type=Path, help="Review a local GLB with matching topology")
    options.add_argument("--plan", action="store_true", help="Check historical source identities")
    args = p.parse_args()
    if args.output:
        blob, _ = build()
        with args.output.open("xb") as f:
            f.write(blob)
        print(json.dumps(dict(bytes=len(blob), sha256=digest(blob))))
    else:
        result = review(args.candidate.read_bytes()) if args.candidate else plan() if args.plan else audit()
        print(json.dumps(result, indent=2, allow_nan=False))
