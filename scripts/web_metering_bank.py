"""Check static plunger positions when three nodes share a morph mesh."""
from pathlib import Path
import sys
from zipfile import ZipFile

import numpy as np
import trimesh

from scripts.prepare_animated_slide import encode, parse


def build():
    scene = trimesh.Scene()
    body = trimesh.creation.cylinder(radius=.009, height=.03, sections=64)
    rod = trimesh.creation.cylinder(radius=.004, height=.018, sections=64)
    rod.apply_translation([0, 0, .010])
    scene.add_geometry(trimesh.util.concatenate([body, rod]), node_name="half", geom_name="pump")
    doc, data = parse(scene.export(file_type="glb"))
    mesh, = doc["meshes"]
    prim, = mesh["primitives"]
    delta = np.zeros((len(body.vertices) + len(rod.vertices), 3), dtype="<f4")
    delta[len(body.vertices):, 2] = .012
    mesh["weights"] = [.5]
    prim["targets"] = [{"POSITION": len(doc["accessors"])}]
    doc["accessors"].append(dict(bufferView=len(doc["bufferViews"]), componentType=5126,
                                 count=len(delta), type="VEC3", min=delta.min(0).tolist(),
                                 max=delta.max(0).tolist()))
    doc["bufferViews"].append(dict(buffer=0, byteOffset=len(data), byteLength=delta.nbytes,
                                   target=34962))
    data += delta.tobytes()
    doc["buffers"][0]["byteLength"] = len(data)
    for name, x, weight in [("low", -.03, 0.), ("high", .03, 1.)]:
        doc["scenes"][0]["nodes"].append(len(doc["nodes"]))
        doc["nodes"].append(dict(name=name, mesh=0, translation=[x, 0, 0], weights=[weight]))
    return encode(doc, data)


def tips(raw):
    doc, data = parse(raw)
    def read(index):
        acc = doc["accessors"][index]
        start = doc["bufferViews"][acc["bufferView"]]["byteOffset"] + acc.get("byteOffset", 0)
        return np.frombuffer(data, "<f4", acc["count"]*3, start).reshape(-1, 3)

    result = []
    for node in doc["nodes"]:
        if "mesh" not in node:
            continue
        mesh = doc["meshes"][node["mesh"]]
        prim, = mesh["primitives"]
        weight, = node.get("weights", mesh["weights"])
        xyz = read(prim["attributes"]["POSITION"]) + weight*read(prim["targets"][0]["POSITION"])
        result.append((node.get("translation", [0])[0], xyz[:, 2].max()*1000))
    return [z for _, z in sorted(result)]


if __name__ == "__main__":
    path = Path("artifacts/beta/metering-bank-001/metering-bank-001.glb")
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = build()
    np.testing.assert_allclose(tips(raw), [19, 25, 31], atol=.00001)
    if not path.exists():
        path.write_bytes(raw)
    assert raw == path.read_bytes()
    if len(sys.argv) == 2:
        with ZipFile(sys.argv[1]) as archive:
            obj, = [n for n in archive.namelist() if n.endswith(".obj")]
            points = np.array([line.split()[1:4] for line in archive.read(obj).splitlines()
                               if line.startswith(b"v ")], float)*1000
        heights = [points[abs(points[:, 0]-x) < 10, 2].max() for x in (-30, 0, 30)]
        print("Tip Z (mm)", heights)
        np.testing.assert_allclose(heights, tips(raw), atol=.00001)
