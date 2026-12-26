"""Count visible source-projected bushing rays with changed uniform vertex color."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

from scripts import compare_complex_bushing_colors as color
from scripts import compare_complex_camera_pair as camera
from scripts.prepare_animated_slide import parse, encode


def uniform_rgba(samples):
    _, rgba = samples
    if rgba is None or not len(rgba) or np.max(np.ptp(rgba, axis=0)) > 1e-8:
        return None
    return rgba[0]


def summarize(rows, source, candidate):
    result = []
    for row in rows:
        name = row["node"]
        a = uniform_rgba(source[name]) if name in source else None
        b = uniform_rgba(candidate[name]) if name in candidate else None
        paired = row["transitions"].get("visible_to_visible", 0)
        delta = float(np.max(np.abs(a-b))) if a is not None and b is not None else None
        result.append(dict(node=name, view=row["view"], paired_visible_rays=paired,
                           color_max_rgba_delta=delta,
                           changed_color_rays=(paired if delta > color.COLOR_TOL else 0)
                           if delta is not None else None,
                           visibility_transitions={k:v for k,v in row["transitions"].items()
                               if (k.split("_to_")[0] == "visible") != (k.split("_to_")[1] == "visible")}))
    return result


def compare(name, blob):
    raw = camera.source_bytes(name)
    view = camera.compare(name, blob)
    rows = summarize(view["rows"], color.colors(raw), color.colors(blob))
    return dict(schema="daedalus.complex_camera_color_screen.v1", source_sha256=camera.PINS[name],
                candidate_sha256=hashlib.sha256(blob).hexdigest(), rows=rows,
                color_tolerance=color.COLOR_TOL,
                scope="Sparse opaque source-projected rays on six registered bushings. "
                      "Only uniform vertex RGBA is assessed. Color is linear glTF vertex data, "
                      "not shaded pixels or detector output.")


def changed_control(raw, target="bushing-0-0"):
    doc, binary = parse(raw)
    node, = [n for n in doc["nodes"] if n.get("name") == target]
    # Detach the primitive and accessor so shared color data is not modified.
    import copy
    mesh = copy.deepcopy(doc["meshes"][node["mesh"]])
    node["mesh"] = len(doc["meshes"])
    doc["meshes"].append(mesh)
    primitive, = mesh["primitives"]
    old = doc["accessors"][primitive["attributes"]["COLOR_0"]]
    view = doc["bufferViews"][old["bufferView"]]
    if old["componentType"] != 5121 or old["type"] != "VEC4" or old.get("byteOffset", 0):
        raise ValueError("Expected packed byte RGBA")
    start = view.get("byteOffset", 0)
    data = bytearray(binary[start:start + old["count"]*4])
    if len(data) != old["count"]*4:
        raise ValueError("Incomplete color buffer")
    data[0::4] = bytes(255-v for v in data[0::4])
    out = bytearray(binary)
    out.extend(bytes(-len(out) % 4))
    view_id = len(doc["bufferViews"])
    doc["bufferViews"].append(dict(buffer=0, byteOffset=len(out), byteLength=len(data)))
    out.extend(data)
    acc = dict(old, bufferView=view_id)
    acc["min"] = [min(data[i::4]) for i in range(4)]
    acc["max"] = [max(data[i::4]) for i in range(4)]
    primitive["attributes"]["COLOR_0"] = len(doc["accessors"])
    doc["accessors"].append(acc)
    doc["buffers"][0]["byteLength"] = len(out)
    return encode(doc, bytes(out))


def control():
    name = "complex-workcell-001.glb"
    raw = camera.source_bytes(name)
    return dict(schema="daedalus.complex_camera_color_control.v1", synthetic=True,
                result=compare(name, changed_control(raw)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", choices=tuple(camera.PINS), nargs="?")
    parser.add_argument("candidate", type=Path, nargs="?")
    args = parser.parse_args()
    if bool(args.source) != bool(args.candidate):
        parser.error("Provide both source and candidate, or neither for control")
    print(json.dumps(compare(args.source, args.candidate.read_bytes()) if args.source else control(),
                     indent=2, allow_nan=False))
