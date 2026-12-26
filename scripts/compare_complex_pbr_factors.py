"""Compare declared glTF metallic and roughness factors by named workcell node."""
import argparse
import copy
import hashlib
import json
from pathlib import Path

import math

from scripts import compare_complex_camera_pair as source
from scripts.prepare_animated_slide import parse, encode

TOL = 1e-5


def factors(blob):
    if len(blob) > 256 * 1024 * 1024:
        raise ValueError("GLB exceeds local size limit")
    doc, _ = parse(blob)
    result = {}
    for node in doc["nodes"]:
        if "mesh" not in node:
            continue
        name = node.get("name")
        if not isinstance(name, str) or not name or name in result:
            raise ValueError("Unique named mesh nodes required")
        primitives = doc["meshes"][node["mesh"]]["primitives"]
        if len(primitives) != 1:
            result[name] = None
            continue
        primitive, = primitives
        mat = doc.get("materials", [])[primitive["material"]] if "material" in primitive else {}
        pbr = mat.get("pbrMetallicRoughness", {})
        values = [pbr.get("metallicFactor", 1.), pbr.get("roughnessFactor", 1.)]
        if any(isinstance(x, bool) or not isinstance(x, (float, int)) or not math.isfinite(x)
               or not 0 <= x <= 1 for x in values):
            raise ValueError("Invalid PBR factor")
        result[name] = dict(metallic=values[0], roughness=values[1],
                            metallic_roughness_texture="metallicRoughnessTexture" in pbr)
    return result


def compare(name, blob):
    raw = source.source_bytes(name)
    a, b = factors(raw), factors(blob)
    rows = {}
    for node in sorted(a.keys() & b.keys()):
        x, y = a[node], b[node]
        if x is None or y is None:
            rows[node] = None
            continue
        rows[node] = dict(metallic_delta=y["metallic"]-x["metallic"],
                          roughness_delta=y["roughness"]-x["roughness"],
                          texture_presence_changed=x["metallic_roughness_texture"] != y["metallic_roughness_texture"])
    changed = [n for n,r in rows.items() if r is not None and
               (abs(r["metallic_delta"]) > TOL or abs(r["roughness_delta"]) > TOL or r["texture_presence_changed"])]
    return dict(schema="daedalus.complex_pbr_factor_compare.v1", source_sha256=source.PINS[name],
                candidate_sha256=hashlib.sha256(blob).hexdigest(), tolerance=TOL,
                missing_nodes=sorted(a.keys()-b.keys()), added_nodes=sorted(b.keys()-a.keys()),
                changed_nodes=changed, unassessed_nodes=[n for n,r in rows.items() if r is None], nodes=rows,
                scope="Declared scalar PBR factors and texture presence on single-primitive nodes. "
                      "Texture content, lighting and rendered appearance are not assessed.")


def changed_control(raw):
    doc, data = parse(raw)
    node, = [n for n in doc["nodes"] if n.get("name") == "bushing-0-0"]
    mesh = copy.deepcopy(doc["meshes"][node["mesh"]])
    node["mesh"] = len(doc["meshes"])
    doc["meshes"].append(mesh)
    primitive, = mesh["primitives"]
    mat = copy.deepcopy(doc["materials"][primitive["material"]]) if "material" in primitive else {}
    mat.setdefault("pbrMetallicRoughness", {}).update(metallicFactor=0., roughnessFactor=.3)
    primitive["material"] = len(doc["materials"])
    doc["materials"].append(mat)
    return encode(doc, data)


def control():
    name = "complex-workcell-001.glb"
    return dict(schema="daedalus.complex_pbr_factor_control.v1", synthetic=True,
                result=compare(name, changed_control(source.source_bytes(name))))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("source", choices=tuple(source.PINS), nargs="?")
    p.add_argument("candidate", type=Path, nargs="?")
    args = p.parse_args()
    if bool(args.source) != bool(args.candidate):
        p.error("Provide both source and candidate, or neither for the control")
    print(json.dumps(compare(args.source, args.candidate.read_bytes()) if args.source else control(),
                     indent=2, allow_nan=False))
