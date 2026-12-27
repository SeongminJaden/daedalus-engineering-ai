"""Review one declared WEB return against the synthetic blended-bushing source."""
import argparse
import hashlib
import io
import json
from pathlib import Path

import numpy as np
from PIL import Image
import trimesh

from scripts import screen_beta_blend_visibility as study
from scripts.bind_beta_evidence_receipt import amount, sha as valid_sha

MAX_BYTES = 256 * 1024 * 1024


def digest(blob):
    return hashlib.sha256(blob).hexdigest()


def surface(blob):
    if len(blob) > MAX_BYTES:
        raise ValueError("GLB exceeds local size limit")
    doc, data = study.parse(blob)
    node_index, = [i for i, n in enumerate(doc["nodes"]) if n.get("name") == study.mask.NAME]
    node = doc["nodes"][node_index]
    parents = {}
    for i, item in enumerate(doc["nodes"]):
        for child in item.get("children", []):
            if child in parents:
                raise ValueError("Ambiguous node parent")
            parents[child] = i
    ancestry, current = set(), node_index
    while current is not None:
        if current in ancestry:
            raise ValueError("Cyclic node hierarchy")
        ancestry.add(current)
        current = parents.get(current)
    if ("skin" in node or any(c["target"].get("node") in ancestry
            for anim in doc.get("animations", []) for c in anim["channels"])):
        raise ValueError("Animated or skinned target is unsupported")
    primitive, = doc["meshes"][node["mesh"]]["primitives"]
    if (primitive.get("mode", 4) != 4 or primitive.get("extensions") or primitive.get("targets")
            or "COLOR_0" in primitive["attributes"]):
        raise ValueError("Unsupported target primitive")
    mat = doc["materials"][primitive["material"]]
    pbr = mat["pbrMetallicRoughness"]
    texref = pbr["baseColorTexture"]
    tex = doc["textures"][texref["index"]]
    sampler = doc.get("samplers", [])[tex["sampler"]] if "sampler" in tex else {}
    if (not mat.get("doubleSided", False) or texref.get("texCoord", 0) != 0
            or texref.get("extensions") or tex.get("extensions") or mat.get("extensions")
            or sampler.get("wrapS", 10497) != 10497 or sampler.get("wrapT", 10497) != 10497):
        raise ValueError("Unsupported material, texture transform or sampler")
    mode = mat.get("alphaMode", "OPAQUE")
    if mode not in ("OPAQUE", "MASK", "BLEND"):
        raise ValueError("Unsupported alpha mode")
    factor = pbr.get("baseColorFactor", [1, 1, 1, 1])[3]
    cutoff = mat.get("alphaCutoff", .5)
    if not np.isfinite([factor, cutoff]).all() or not 0 <= factor <= 1 or not 0 <= cutoff <= 1:
        raise ValueError("Invalid alpha factors")
    triangles, uv, image = study.seams.node_arrays(doc, data, study.mask.NAME)
    view = doc["bufferViews"][doc["images"][image]["bufferView"]]
    offset = view.get("byteOffset", 0)
    if view["buffer"] != 0 or offset+view["byteLength"] > len(data):
        raise ValueError("Invalid embedded image")
    with Image.open(io.BytesIO(data[offset:offset+view["byteLength"]])) as im:
        if im.width*im.height > 16_777_216:
            raise ValueError("Texture exceeds local pixel limit")
        alpha = np.array(im.convert("RGBA").getchannel("A"))
    scene = trimesh.load_scene(io.BytesIO(blob), file_type="glb", process=False)
    transform, _ = scene.graph[study.mask.NAME]
    if not np.isfinite(transform).all() or abs(np.linalg.det(transform[:3, :3])) < 1e-12:
        raise ValueError("Invalid target transform")
    world = trimesh.transform_points(triangles.reshape(-1, 3), transform).reshape(-1, 3, 3)
    return world, uv, alpha, factor, mode, cutoff


def compare(candidate):
    source = study.source()
    pinned = json.loads((Path(__file__).resolve().parents[1] /
                         "docs/physical_ai/beta-blend-visibility-v1.json").read_text())["source_sha256"]
    if digest(source) != pinned:
        raise ValueError("Changed synthetic source")
    a, b = surface(source), surface(candidate)
    rows = {}
    phases = (np.arange(study.GRID)+.5)/study.GRID
    for name, axis in (("axial", 1), ("side", 0)):
        xy = a[0][:, :, [i for i in range(3) if i != axis]]
        low, high = xy.min(axis=(0, 1)), xy.max(axis=(0, 1))
        rays = np.array([low+(high-low)*[x, y] for x in phases for y in phases])
        def trace(s):
            tri, uv, alpha, factor, mode, cutoff = s
            return study.transmission(tri, uv, alpha, rays, axis, factor, mode, cutoff)
        first, second = trace(a), trace(b)
        delta = np.array([y["background"]-x["background"] for x, y in zip(first, second, strict=True)])
        rows[name] = dict(rays=len(rays), mean_absolute_background_change=float(np.abs(delta).mean()),
                          max_absolute_background_change=float(np.abs(delta).max()),
                          geometric_hit_changes=sum((x["layers"] > 0) != (y["layers"] > 0)
                                                    for x, y in zip(first, second, strict=True)))
    return dict(source_sha256=pinned, output_sha256=digest(candidate), source_mode=a[4], output_mode=b[4],
                grid=study.GRID, views=rows, evidence_authenticity_verified=False,
                scope="Fixed source-world rays on one static target. Background coefficient changes "
                      "can reflect geometry or alpha changes. No renderer or detector is measured.")


def review(receipt, candidate):
    source = study.source()
    if (receipt.get("schema") != "daedalus.beta_run_receipt.v1" or receipt.get("track") != "web"
            or receipt.get("status") != "completed" or valid_sha(receipt.get("input_sha256")) != digest(source)
            or valid_sha(receipt.get("output_sha256")) != digest(candidate)):
        raise ValueError("WEB receipt identity mismatch")
    for key in ("run_id", "build", "preset", "receipt_reference"):
        if not isinstance(receipt.get(key), str) or not receipt[key].strip():
            raise ValueError("Missing receipt identity")
    valid_sha(receipt.get("settings_sha256"))
    if amount(receipt.get("posted_debit")) > amount(receipt.get("quoted_credits")):
        raise ValueError("Debit exceeds quote")
    amount(receipt.get("elapsed_seconds"))
    return dict(track="web", run_id=receipt["run_id"], measurement=compare(candidate))


def controls():
    source = study.source()
    doc, data = study.parse(source)
    node, = [n for n in doc["nodes"] if n.get("name") == study.mask.NAME]
    primitive, = doc["meshes"][node["mesh"]]["primitives"]
    doc["materials"][primitive["material"]]["alphaMode"] = "OPAQUE"
    return dict(schema="daedalus.beta_blend_review_controls.v1", service_result=False,
                identity=compare(source), opaque=compare(study.encode(doc, data)))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    group = p.add_mutually_exclusive_group(required=True)
    group.add_argument("--web", nargs=2, type=Path, metavar=("RECEIPT", "RETURN"))
    group.add_argument("--controls", action="store_true")
    args = p.parse_args()
    if args.controls:
        result = controls()
    else:
        receipt, returned = args.web
        if returned.stat().st_size > MAX_BYTES:
            p.error("Return exceeds local size limit")
        result = review(json.loads(receipt.read_bytes()), returned.read_bytes())
    print(json.dumps(result, indent=2, allow_nan=False))
