"""Compare discrete and interpolated views of one synthetic tactile contact."""

import hashlib
from pathlib import Path

import numpy as np
import trimesh
from PIL import Image

from scripts.prepare_animated_slide import encode, parse


def build():
    grid = Image.new("RGB", (5, 5))
    grid.putpixel((2, 2), (255, 0, 0))
    scene = trimesh.Scene()
    for name, x in [("discrete", -0.03), ("interpolated", 0.03)]:
        mesh = trimesh.Trimesh(
            np.array([[-1, -1, 0], [1, -1, 0], [1, 1, 0], [-1, 1, 0]]) * 0.02
            + [x, 0, 0],
            [[0, 1, 2], [0, 2, 3]],
            process=False,
        )
        material = trimesh.visual.material.PBRMaterial(
            name=name,
            baseColorFactor=[0, 0, 0, 255],
            metallicFactor=0.0,
            roughnessFactor=1.0,
            emissiveTexture=grid,
            emissiveFactor=[1.0, 1.0, 1.0],
        )
        mesh.visual = trimesh.visual.TextureVisuals(
            uv=[[0, 0], [1, 0], [1, 1], [0, 1]], material=material
        )
        scene.add_geometry(mesh, node_name=name, geom_name=name)
    doc, data = parse(scene.export(file_type="glb", include_normals=True))
    doc["images"] = doc["images"][:1]
    doc["samplers"] = [{"magFilter": f, "minFilter": f} for f in (9728, 9729)]
    doc["textures"] = [{"source": 0, "sampler": i} for i in range(2)]
    for material in doc["materials"]:
        material["emissiveTexture"]["index"] = ["discrete", "interpolated"].index(
            material["name"]
        )
    return encode(doc, data)


if __name__ == "__main__":
    path = Path("artifacts/beta/pressure-grid-001/pressure-grid-001.glb")
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = build()
    if not path.exists():
        path.write_bytes(raw)
    if path.read_bytes() != raw:
        raise SystemExit("Existing source differs")
    print(len(raw), hashlib.sha256(raw).hexdigest())
