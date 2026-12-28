"""Check decoded WEB 400 bounds and a mesh-local section at X = 579.98 mm."""
from hashlib import sha256
import json
from pathlib import Path
import sys

import DracoPy
import numpy as np

from scripts.prepare_animated_slide import parse

PLANE = 0.57998


def inspect(blob):
    doc, binary = parse(blob)
    total = outside = 0
    sections = []
    for mesh in doc["meshes"]:
        for prim in mesh["primitives"]:
            index = prim["attributes"]["POSITION"]
            acc = doc["accessors"][index]
            draco = prim.get("extensions", {}).get("KHR_draco_mesh_compression")
            view = doc["bufferViews"][draco["bufferView"] if draco else acc["bufferView"]]
            start = view.get("byteOffset", 0)
            if draco:
                decoded = DracoPy.decode(bytes(binary[start:start + view["byteLength"]]))
                points = decoded.get_attribute_by_unique_id(draco["attributes"]["POSITION"])["data"]
            else:
                points = np.ndarray((acc["count"], 3), "<f4", binary,
                                    start + acc.get("byteOffset", 0), (view.get("byteStride", 12), 4))
            if points.shape != (acc["count"], 3) or not np.isfinite(points).all():
                raise ValueError("Invalid position array")
            lo, hi = np.float32(acc["min"]), np.float32(acc["max"])
            total += 1
            outside += int(np.maximum(lo - points, points - hi).max() > 1e-7)
            if mesh["name"] == "roller-12":
                row = dict(accessor=index, declared_min=float(lo[0]),
                           decoded_min=float(points[:, 0].min()))
                if draco:
                    x = points[decoded.faces, 0].astype(float)
                    row["crossing_faces"] = int(((x.min(1) < PLANE) & (x.max(1) > PLANE)).sum())
                sections.append(row)
    return dict(primitives=total, outside=outside, roller=sections)


def check(directory):
    archive = Path(__file__).resolve().parents[1] / "docs/physical_ai/workcell-web-400.json"
    refs = json.loads(archive.read_bytes())["geometry"]
    rows = {}
    for key, name in (("source", "workcell.glb"), ("export", "workcell_glb.low.glb")):
        blob = (directory / name).read_bytes()
        if sha256(blob).hexdigest() != refs[key]["sha256"]:
            raise ValueError("Expected archived WEB 400 pair")
        rows[key] = inspect(blob)
    return rows


if __name__ == "__main__":
    print(json.dumps(check(Path(sys.argv[1])), indent=2))
