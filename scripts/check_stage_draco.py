"""Compare WEB 348 accessor counts with the archived Draco payload."""
import hashlib
import json
from pathlib import Path
import sys
import zipfile

import DracoPy
import numpy as np

from scripts.prepare_animated_slide import parse

ROOT = Path(__file__).resolve().parents[1] / "docs/physical_ai"


def audit(blob):
    doc, binary = parse(blob)
    rows = []
    for mesh in doc["meshes"]:
        for index, prim in enumerate(mesh["primitives"]):
            attrs = prim["attributes"]
            sizes = {doc["accessors"][a]["count"] for a in attrs.values()}
            if len(sizes) != 1 or prim.get("mode", 4) != 4:
                raise ValueError("Expected equal attribute lengths and triangles")
            declared = sizes.pop()
            ext = prim.get("extensions", {}).get("KHR_draco_mesh_compression")
            if ext:
                view = doc["bufferViews"][ext["bufferView"]]
                start = view.get("byteOffset", 0)
                decoded = DracoPy.decode(bytes(binary[start:start + view["byteLength"]]))
                count, faces = len(decoded.points), decoded.faces
            else:
                acc = doc["accessors"][prim["indices"]]
                view = doc["bufferViews"][acc["bufferView"]]
                start = view.get("byteOffset", 0) + acc.get("byteOffset", 0)
                dtype = {5121: "u1", 5123: "<u2", 5125: "<u4"}[acc["componentType"]]
                faces = np.frombuffer(binary, dtype, acc["count"], start).reshape(-1, 3)
                count = declared
            if faces.size != doc["accessors"][prim["indices"]]["count"] or faces.max() >= count:
                raise ValueError("Unexpected triangle stream")
            rows.append(dict(mesh=mesh["name"], primitive=index, declared=declared,
                             points=count, triangles=len(faces), max_index=int(faces.max()),
                             beyond_declared=int((faces >= declared).any(axis=1).sum())))
    return rows


def report(path):
    refs = json.loads((ROOT / "inspection-stage-web-348.json").read_bytes())["measurements"]
    with zipfile.ZipFile(ROOT / "inspection-stage-001.zip") as archive:
        source = archive.read("inspection-stage.glb")
    result = {}
    for key, blob in (("source", source), ("returned", path.read_bytes())):
        if hashlib.sha256(blob).hexdigest() != refs[key]["sha256"]:
            raise ValueError("Wrong WEB 348 artifact")
        result[key] = audit(blob)
    return result


if __name__ == "__main__":
    print(json.dumps(report(Path(sys.argv[1])), indent=2))
