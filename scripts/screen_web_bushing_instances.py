"""Share repeated textured bushings while checking world-space geometry."""
import hashlib
import json

import numpy as np

from scripts import compact_web_animation_keys as compact
from scripts import prepare_web_textured_bank as bank
from scripts.prepare_animated_slide import encode, parse

TOL_M = 2e-7
TOL_UV = 2e-6


def instance(blob):
    doc, data = parse(blob)
    nodes = []
    animated = {c["target"].get("node") for a in doc.get("animations", []) for c in a["channels"]}
    for name in bank.bank.NAMES[:12]:
        node, = [n for n in doc["nodes"] if n.get("name") == name]
        if next(i for i, n in enumerate(doc["nodes"]) if n is node) in animated:
            raise ValueError("Animated target node")
        if any(k in node for k in ("matrix", "translation", "rotation", "scale", "children", "skin", "weights")):
            raise ValueError("Expected an identity leaf")
        mesh = doc["meshes"][node["mesh"]]
        primitive, = mesh["primitives"]
        if set(primitive["attributes"]) != {"POSITION", "TEXCOORD_0"} or set(primitive)-{"attributes", "indices", "material", "mode"}:
            raise ValueError("Unsupported primitive")
        p = bank.accessor(doc, data, primitive["attributes"]["POSITION"], 5126, "VEC3", 3, "<f4")
        uv = bank.accessor(doc, data, primitive["attributes"]["TEXCOORD_0"], 5126, "VEC2", 2, "<f4")
        faces = bank.accessor(doc, data, primitive["indices"], 5125, "SCALAR", 1, "<u4")
        nodes.append((node, primitive, p, uv, faces))
    root, ref, rp, ru, rf = nodes[0]
    reference_mesh = root["mesh"]
    old_meshes = {node["mesh"] for node, *_ in nodes[1:]}
    targeted = {id(node) for node, *_ in nodes}
    if any(n.get("mesh") in old_meshes and id(n) not in targeted for n in doc["nodes"]):
        raise ValueError("A target mesh is shared with an unrelated node")
    errors = []
    for node, primitive, p, uv, faces in nodes:
        if (p.shape != rp.shape or uv.shape != ru.shape or not np.array_equal(faces, rf)
                or primitive.get("material") != ref.get("material") or primitive.get("mode", 4) != ref.get("mode", 4)):
            raise ValueError("Bushing attributes or topology differ")
        translation = p[0].astype(float)-rp[0].astype(float)
        error = float(np.linalg.norm(p-(rp.astype(float)+translation), axis=1).max())
        uv_error = float(np.abs(uv-ru).max())
        if error > TOL_M or uv_error > TOL_UV:
            raise ValueError("Bushing geometry or UV exceeds translation tolerance")
        errors.append(dict(node=node["name"], max_parent_vertex_error_m=error, max_uv_error=uv_error))
        node["mesh"] = reference_mesh
        if np.any(translation):
            node["translation"] = translation.tolist()
    used = sorted({n["mesh"] for n in doc["nodes"] if "mesh" in n})
    remap = {old: new for new, old in enumerate(used)}
    for node in doc["nodes"]:
        if "mesh" in node:
            node["mesh"] = remap[node["mesh"]]
    doc["meshes"] = [doc["meshes"][i] for i in used]
    return compact.compact(encode(doc, data)), errors


def audit():
    source, manifest = bank.bank.choose.export.candidate()
    base = compact.compact(bank.build(bank.bank.build(source, 12)))
    candidate, errors = instance(base)
    return dict(schema="daedalus.web_bushing_instances.v1", source_sha256=manifest["glb_sha256"],
                base_sha256=hashlib.sha256(base).hexdigest(), candidate_sha256=hashlib.sha256(candidate).hexdigest(),
                base_bytes=len(base), candidate_bytes=len(candidate), bytes_saved=len(base)-len(candidate),
                tolerance_m=TOL_M, tolerance_uv=TOL_UV, nodes=errors,
                scope="Translation-only mesh reuse on 12 synthetic textured bushings. "
                      "Positions and UVs are checked within explicit tolerances in each parent frame, with exact indices and material. "
                      "No WEB processing or renderer behavior is measured.")


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, allow_nan=False))
