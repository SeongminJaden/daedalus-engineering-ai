"""Compare uniform effective glTF base colors on named workcell bushings."""
import argparse
import copy
import hashlib
import json
from pathlib import Path

import numpy as np

from scripts import compare_complex_bushing_colors as vertex
from scripts import compare_complex_camera_pair as source
from scripts.prepare_animated_slide import parse, encode
from scripts.screen_complex_camera_colors import uniform_rgba


def materials(blob):
    # Reuse the flat-scene and accessor checks before interpreting material bindings.
    colors = vertex.colors(blob)
    doc, _ = parse(blob)
    result = {}
    for node in doc["nodes"]:
        name = node.get("name", "")
        if name not in colors:
            continue
        primitive, = doc["meshes"][node["mesh"]]["primitives"]
        mat = doc.get("materials", [])[primitive["material"]] if "material" in primitive else {}
        pbr = mat.get("pbrMetallicRoughness", {})
        factor = np.asarray(pbr.get("baseColorFactor", [1., 1., 1., 1.]), dtype=float)
        if factor.shape != (4,) or not np.isfinite(factor).all() or np.any((factor < 0) | (factor > 1)):
            raise ValueError("Invalid base color factor")
        rgba = uniform_rgba(colors[name]) if colors[name][1] is not None else np.ones(4)
        textured = "baseColorTexture" in pbr
        result[name] = dict(effective=None if rgba is None or textured else rgba * factor,
                            textured=textured, alpha_mode=mat.get("alphaMode", "OPAQUE"),
                            double_sided=mat.get("doubleSided", False),
                            vertex_color_present=colors[name][1] is not None)
    return result


def compare(name, blob):
    raw = source.source_bytes(name)
    a, b = materials(raw), materials(blob)
    rows = {}
    for key in sorted(a.keys() & b.keys()):
        x, y = a[key], b[key]
        delta = (float(np.max(np.abs(x["effective"] - y["effective"])))
                 if x["effective"] is not None and y["effective"] is not None else None)
        rows[key] = dict(base_color_max_delta=delta,
                         base_color_changed=None if delta is None else delta > vertex.COLOR_TOL,
                         source_textured=x["textured"], candidate_textured=y["textured"],
                         alpha_mode_changed=x["alpha_mode"] != y["alpha_mode"],
                         double_sided_changed=x["double_sided"] != y["double_sided"],
                         vertex_color_present=y["vertex_color_present"])
    return dict(schema="daedalus.complex_bushing_materials.v1", source_sha256=source.PINS[name],
                candidate_sha256=hashlib.sha256(blob).hexdigest(),
                missing_nodes=sorted(a.keys()-b.keys()), added_nodes=sorted(b.keys()-a.keys()),
                changed_nodes=[k for k,r in rows.items() if r["base_color_changed"] is True],
                unassessed_nodes=[k for k,r in rows.items() if r["base_color_changed"] is None],
                nodes=rows, scope="Uniform linear base-color factor times vertex RGBA. "
                    "Textured or varying-color surfaces are unassessed. Alpha mode and sidedness "
                    "are reported separately. Lighting, metallic response and rendered pixels are not measured.")


def changed_control(raw):
    doc, binary = parse(raw)
    node, = [n for n in doc["nodes"] if n.get("name") == "bushing-0-0"]
    mesh = copy.deepcopy(doc["meshes"][node["mesh"]])
    node["mesh"] = len(doc["meshes"])
    doc["meshes"].append(mesh)
    primitive, = mesh["primitives"]
    mat = copy.deepcopy(doc["materials"][primitive["material"]]) if "material" in primitive else {}
    mat.setdefault("pbrMetallicRoughness", {})["baseColorFactor"] = [.4, 1., 1., 1.]
    primitive["material"] = len(doc["materials"])
    doc["materials"].append(mat)
    return encode(doc, binary)


def control():
    name = "complex-workcell-001.glb"
    raw = source.source_bytes(name)
    result = compare(name, changed_control(raw))
    return dict(schema="daedalus.complex_bushing_material_control.v1", synthetic=True, result=result)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", choices=tuple(source.PINS), nargs="?")
    parser.add_argument("candidate", type=Path, nargs="?")
    args = parser.parse_args()
    if bool(args.source) != bool(args.candidate):
        parser.error("Provide both source and candidate, or neither for controls")
    print(json.dumps(compare(args.source, args.candidate.read_bytes()) if args.source else control(),
                     indent=2, allow_nan=False))
