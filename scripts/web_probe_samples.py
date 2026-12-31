"""Paired sets of accepted probe samples on a synthetic inspection table."""
from pathlib import Path

import numpy as np
import trimesh

from scripts.prepare_animated_slide import encode, parse


def build():
    table = trimesh.creation.box([.14, .01, .10])
    table.apply_translation([0, -.005, 0])
    doc, data = parse(table.export(file_type="glb"))
    for name, z in (("direct", -.025), ("selected", .025)):
        xs = [-.05, .05] if name == "direct" else [-.05, -.005, .005, .05]
        points = np.array([[x, .01, z] for x in xs], dtype="<f4")
        primitive = dict(mode=0, attributes=dict(POSITION=len(doc["accessors"])))
        doc["accessors"].append(dict(bufferView=len(doc["bufferViews"]), componentType=5126,
                                     count=len(xs), type="VEC3", min=points.min(0).tolist(),
                                     max=points.max(0).tolist()))
        doc["bufferViews"].append(dict(buffer=0, byteOffset=len(data),
                                       byteLength=points.nbytes, target=34962))
        data += points.tobytes()
        if name == "selected":
            primitive["indices"] = len(doc["accessors"])
            doc["accessors"].append(dict(bufferView=len(doc["bufferViews"]), componentType=5123,
                                         count=2, type="SCALAR"))
            doc["bufferViews"].append(dict(buffer=0, byteOffset=len(data), byteLength=4, target=34963))
            data += np.array([0, 3], dtype="<u2").tobytes()
        doc["scenes"][0]["nodes"].append(len(doc["nodes"]))
        doc["nodes"].append(dict(name=name, mesh=len(doc["meshes"])))
        doc["meshes"].append(dict(name=name, primitives=[primitive]))
    doc["buffers"][0]["byteLength"] = len(data)
    return encode(doc, data)


if __name__ == "__main__":
    path = Path("artifacts/beta/probe-samples-001/probe-samples-001.glb")
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = build()
    if not path.exists():
        path.write_bytes(raw)
    assert path.read_bytes() == raw
