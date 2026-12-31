"""Three vertical pipe signs with equivalent atlas coordinates."""

from io import BytesIO
from pathlib import Path
import math

import numpy as np
import trimesh

from scripts.web_flow_atlas import EXT, build as atlas, encode, parse


def build():
    image = (
        trimesh.load_scene(BytesIO(atlas()), file_type="glb")
        .geometry["atlas"]
        .visual.material.baseColorTexture
    )
    scene = trimesh.Scene()
    for name, x, uv in [
        ("combined", -0.08, [[0, 0], [1, 0], [1, 1], [0, 1]]),
        ("rotation", 0, [[0, 0.5], [1, 0.5], [1, 1], [0, 1]]),
        ("baked", 0.08, [[0.5, 1], [0.5, 0], [1, 0], [1, 1]]),
    ]:
        corners = np.array(
            [
                [-0.032, -0.064, 0],
                [0.032, -0.064, 0],
                [0.032, 0.064, 0],
                [-0.032, 0.064, 0],
            ]
        )
        plate = trimesh.Trimesh(
            corners + [x, 0, 0], [[0, 1, 2], [0, 2, 3]], process=False
        )
        mat = trimesh.visual.material.PBRMaterial(
            name=name, baseColorTexture=image, metallicFactor=0.0, roughnessFactor=0.8
        )
        plate.visual = trimesh.visual.TextureVisuals(uv=uv, material=mat)
        scene.add_geometry(plate, node_name=name, geom_name=name)
    doc, binary = parse(scene.export(file_type="glb", include_normals=True))
    for mat in doc["materials"]:
        tex = mat["pbrMetallicRoughness"]["baseColorTexture"]
        if mat["name"] != "baked":
            scale = [1, 0.5] if mat["name"] == "combined" else [1, 1]
            tex["extensions"] = {
                EXT: dict(offset=[1, 0], rotation=math.pi / 2, scale=scale)
            }
    doc["extensionsUsed"] = doc["extensionsRequired"] = [EXT]
    return encode(doc, binary)


if __name__ == "__main__":
    path = Path("artifacts/beta/riser-001/riser-001.glb")
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = build()
    if not path.exists():
        path.write_bytes(raw)
    assert path.read_bytes() == raw
