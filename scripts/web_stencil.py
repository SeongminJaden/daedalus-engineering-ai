"""Three machine vision stencils with the same nominal 40 mm opening."""

from pathlib import Path

import numpy as np
import trimesh
from PIL import Image

from scripts.prepare_animated_slide import encode, parse


def build():
    scene = trimesh.Scene()
    for name, y in [("vertex", 30), ("texture", 0), ("cutout", -30), ("back", 0)]:
        left = 0 if name == "cutout" else -40
        h = 42 if name == "back" else 12
        z = -2 if name == "back" else 0
        points = (
            np.array(
                [[left, y - h, z], [40, y - h, z], [40, y + h, z], [left, y + h, z]]
            )
            * 0.001
        )
        part = trimesh.Trimesh(points, [[0, 1, 2], [0, 2, 3]], process=False)
        if name == "vertex":
            part.visual.vertex_colors = [[255, 255, 255, a] for a in (0, 255, 255, 0)]
        else:
            mat = trimesh.visual.material.PBRMaterial(
                name=name,
                baseColorFactor=[0, 0, 255, 255] if name == "back" else [255] * 4,
                metallicFactor=0.0,
                roughnessFactor=1.0,
            )
            if name == "texture":
                pixels = np.full((8, 256, 4), 255, np.uint8)
                pixels[:, :, 3] = np.arange(256)
                mat.baseColorTexture = Image.fromarray(pixels)
                mat.alphaMode = "MASK"
                mat.alphaCutoff = 0.5
            uv = [[0, 0], [1, 0], [1, 1], [0, 1]] if name == "texture" else None
            part.visual = trimesh.visual.TextureVisuals(uv=uv, material=mat)
        scene.add_geometry(part, node_name=name, geom_name=name)
    doc, data = parse(scene.export(file_type="glb", include_normals=True))
    vertex = next(m for m in doc["meshes"] if m["name"] == "vertex")
    vertex["primitives"][0]["material"] = len(doc["materials"])
    doc["materials"].append(
        {
            "name": "vertex",
            "alphaMode": "MASK",
            "alphaCutoff": 0.5,
            "pbrMetallicRoughness": {
                "baseColorFactor": [1] * 4,
                "metallicFactor": 0.0,
                "roughnessFactor": 1.0,
            },
        }
    )
    return encode(doc, data)


if __name__ == "__main__":
    path = Path("artifacts/beta/stencil-001/stencil-001.glb")
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = build()
    if not path.exists():
        path.write_bytes(raw)
    assert path.read_bytes() == raw
