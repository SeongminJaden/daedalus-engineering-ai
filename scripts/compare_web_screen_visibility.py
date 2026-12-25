"""Measure the camera consequence of an open inspection screen control."""
import argparse
import json
from pathlib import Path

import numpy as np

from scripts.audit_web_occlusion_return import compare
from scripts.prepare_animated_slide import encode, parse
from scripts.prepare_web_occlusion_workcell import SCREEN, prepare


def open_screen(blob):
    """Remove both y-facing sides of the authored box, retaining its other faces."""
    doc, data = parse(blob)
    node, = [n for n in doc["nodes"] if n.get("name") == SCREEN]
    primitive, = doc["meshes"][node["mesh"]]["primitives"]
    def read(index, dtype, width):
        acc = doc["accessors"][index]
        view = doc["bufferViews"][acc["bufferView"]]
        if view["buffer"] != 0 or "byteStride" in view or "sparse" in acc:
            raise ValueError("Unsupported screen accessor")
        return np.frombuffer(data, dtype=dtype, count=acc["count"]*width,
                             offset=view.get("byteOffset", 0)+acc.get("byteOffset", 0)).reshape(-1, width)
    ia, pa = doc["accessors"][primitive["indices"]], doc["accessors"][primitive["attributes"]["POSITION"]]
    if ia["componentType"] != 5123 or ia["type"] != "SCALAR" or pa["componentType"] != 5126 or pa["type"] != "VEC3":
        raise ValueError("Unsupported screen layout")
    faces = read(primitive["indices"], "<u2", 1).reshape(-1, 3)
    vertices = read(primitive["attributes"]["POSITION"], "<f4", 3)
    y = vertices[faces, 1]
    keep = np.ptp(y, axis=1) > 1e-8
    if len(faces) != 12 or int((~keep).sum()) != 4 or len(data) % 4:
        raise ValueError("Expected the registered box screen")
    indices = faces[keep].astype("<u2").reshape(-1)
    doc["bufferViews"].append(dict(buffer=0, byteOffset=len(data), byteLength=indices.nbytes, target=34963))
    accessor = dict(ia, bufferView=len(doc["bufferViews"])-1, count=len(indices))
    for field in ("byteOffset", "min", "max"):
        accessor.pop(field, None)
    doc["accessors"].append(accessor)
    primitive["indices"] = len(doc["accessors"])-1
    data += indices.tobytes()
    data += bytes(-len(data) % 4)
    doc["buffers"][0]["byteLength"] = len(data)
    return encode(doc, data)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("candidate", type=Path, nargs="?")
    args = p.parse_args()
    source, _ = prepare()
    result = compare(args.candidate.read_bytes()) if args.candidate else compare(open_screen(source))
    print(json.dumps(result, indent=2, allow_nan=False))
