"""Compare interleaved normalized UVs with float UVs on two sorter labels."""
from pathlib import Path

import numpy as np
from PIL import Image
import trimesh

from scripts.prepare_animated_slide import encode, parse


def build():
    bits = np.unpackbits(np.array([0xD3, 0x28], dtype=np.uint8))
    image = Image.fromarray(np.tile(np.repeat(bits * 255, 16), (64, 1))).convert("RGB")
    scene = trimesh.Scene()
    for name, y in [("packed", .04), ("control", -.04)]:
        mesh = trimesh.Trimesh(
            [[-.08, y-.02, 0], [.08, y-.02, 0], [.08, y+.02, 0], [-.08, y+.02, 0]],
            [[0, 1, 2], [0, 2, 3]], process=False)
        mesh.visual = trimesh.visual.TextureVisuals(
            uv=[[0, 0], [1, 0], [1, 1], [0, 1]],
            material=trimesh.visual.material.PBRMaterial(
                name=name, baseColorTexture=image, metallicFactor=0, roughnessFactor=.8))
        scene.add_geometry(mesh, node_name=name, geom_name=name)
    doc, data = parse(scene.export(file_type="glb", include_normals=True))
    packed = next(m for m in doc["meshes"] if m["name"] == "packed")
    attrs = packed["primitives"][0]["attributes"]
    pos = doc["accessors"][attrs["POSITION"]]
    view = doc["bufferViews"][pos["bufferView"]]
    start = view.get("byteOffset", 0)
    xyz = np.frombuffer(data, "<f4", 12, start).reshape(4, 3)
    records = b"".join(p.tobytes() + np.array(uv, "<u2").tobytes()
                       for p, uv in zip(xyz, [(0, 65535), (65535, 65535),
                                              (65535, 0), (0, 0)], strict=True))
    view.update(byteOffset=len(data), byteStride=16, byteLength=len(records), target=34962)
    attrs["TEXCOORD_0"] = len(doc["accessors"])
    doc["accessors"].append(dict(bufferView=pos["bufferView"], byteOffset=12,
                                 componentType=5123, normalized=True, count=4, type="VEC2"))
    doc["buffers"][0]["byteLength"] = len(data) + len(records)
    return encode(doc, data + records)


if __name__ == "__main__":
    path = Path("artifacts/beta/sort-lane-001/sort-lane-001.glb")
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = build()
    if not path.exists():
        path.write_bytes(raw)
    assert raw == path.read_bytes()
