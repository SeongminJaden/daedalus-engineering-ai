"""Cable centrelines routed around identical rectangular keep-outs."""
from pathlib import Path

import numpy as np
import trimesh

from scripts.prepare_animated_slide import encode, parse


def build():
    scene = trimesh.Scene()
    for z in (-.03, .03):
        block = trimesh.creation.box([.04, .03, .02])
        block.apply_translation([0, 0, z])
        scene.add_geometry(block)
    doc, data = parse(scene.export(file_type="glb"))
    route = np.array([[-60, 0], [-30, 0], [-30, 25], [30, 25], [30, 0], [60, 0]])
    for name, z in (("direct", -30), ("indexed", 30)):
        points = np.column_stack((route, np.full(6, z))).astype("<f4") / 1000
        order = [0, 1, 4, 2, 3, 5] if name == "indexed" else range(6)
        prim = dict(mode=3, attributes=dict(POSITION=len(doc["accessors"])))
        doc["accessors"].append(dict(bufferView=len(doc["bufferViews"]), componentType=5126,
                                     count=6, type="VEC3", min=points.min(0).tolist(),
                                     max=points.max(0).tolist()))
        doc["bufferViews"].append(dict(buffer=0, byteOffset=len(data), byteLength=72, target=34962))
        data += points[order].tobytes()
        if name == "indexed":
            prim["indices"] = len(doc["accessors"])
            doc["accessors"].append(dict(bufferView=len(doc["bufferViews"]), componentType=5123,
                                         count=6, type="SCALAR"))
            doc["bufferViews"].append(dict(buffer=0, byteOffset=len(data), byteLength=12, target=34963))
            data += np.argsort(order).astype("<u2").tobytes()
        doc["scenes"][0]["nodes"].append(len(doc["nodes"]))
        doc["nodes"].append(dict(name=name, mesh=len(doc["meshes"])))
        doc["meshes"].append(dict(name=name, primitives=[prim]))
    doc["buffers"][0]["byteLength"] = len(data)
    return encode(doc, data)


if __name__ == "__main__":
    path = Path("artifacts/beta/harness-paths-001/harness-paths-001.glb")
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = build()
    if not path.exists():
        path.write_bytes(raw)
    assert path.read_bytes() == raw
