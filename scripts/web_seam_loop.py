"""Three equivalent closed weld paths on a synthetic enclosure lid."""
from pathlib import Path

import numpy as np
import trimesh

from scripts.prepare_animated_slide import encode, parse


def build():
    lid = trimesh.creation.box([.30, .08, .004])
    lid.apply_translation([0, 0, -.002])
    doc, data = parse(lid.scene().export(file_type="glb"))

    def accessor(values, element, target, **extra):
        nonlocal data
        doc["accessors"].append(dict(bufferView=len(doc["bufferViews"]), componentType=element,
                                     count=len(values), **extra))
        doc["bufferViews"].append(dict(buffer=0, byteOffset=len(data), byteLength=values.nbytes,
                                       target=target))
        data += values.tobytes()
        return len(doc["accessors"]) - 1

    for name, mode, x in [("loop", 2, -100), ("strip", 3, 0), ("pairs", 1, 100)]:
        pts = np.array([[-30, -20, 1], [30, -20, 1], [30, 20, 1], [-30, 20, 1]])
        if mode == 3:
            pts = pts[[0, 1, 2, 3, 0]]
        pts = ((pts + [x, 0, 0]) / 1000).astype("<f4")
        pos = accessor(pts, 5126, 34962, type="VEC3", min=pts.min(0).tolist(),
                       max=pts.max(0).tolist())
        prim = dict(mode=mode, attributes=dict(POSITION=pos))
        if mode == 1:
            edges = np.array([0, 1, 1, 2, 2, 3, 3, 0], dtype="<u2")
            prim["indices"] = accessor(edges, 5123, 34963, type="SCALAR")
        doc["scenes"][0]["nodes"].append(len(doc["nodes"]))
        doc["nodes"].append(dict(name=name, mesh=len(doc["meshes"])))
        doc["meshes"].append(dict(name=name, primitives=[prim]))
    doc["buffers"][0]["byteLength"] = len(data)
    return encode(doc, data)


if __name__ == "__main__":
    path = Path("artifacts/beta/seam-loop-001/seam-loop-001.glb")
    raw = build()
    if not path.exists():
        path.write_bytes(raw)
    assert path.read_bytes() == raw
