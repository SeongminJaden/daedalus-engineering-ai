"""Twin AGV ramp lanes with the same finish encoded two ways."""
from pathlib import Path
import hashlib

import numpy as np
from PIL import Image
import trimesh


def build():
    rng = np.random.default_rng(742)
    row, col = np.indices((1024, 512))
    aggregate = rng.integers(-14, 15, row.shape)
    for size, amplitude in [(32, 9), (128, 6)]:
        field = rng.integers(0, 2*amplitude+1, (2*size, size), dtype=np.uint8)
        aggregate += np.asarray(Image.fromarray(field).resize((512, 1024)), dtype=int) - amplitude
    wet = ((col-168)/129)**2 + ((row-508)/365)**2 + aggregate*.006 < 1
    rgb = aggregate[:, :, None] + np.array([145, 143, 137])
    rgb[wet] -= 38
    rgb[(row % 256) < 3] -= 44
    rgb[((col < 26) | (col >= 486)) & (row % 128 < 93)] = [235, 177, 37]
    color = Image.fromarray(rgb.clip(0, 255).astype(np.uint8))
    packed = np.zeros((*row.shape, 3), dtype=np.uint8)
    packed[:, :, 1] = np.where(wet, 48, 208)
    scene = trimesh.Scene()
    for name, x, divisor in [('scaled', -.51, 1), ('baked', .51, 2)]:
        vertices = np.array([[-.5,.12,-1], [.5,.12,-1], [.5,0,1], [-.5,0,1]])
        mesh = trimesh.Trimesh(vertices + [x,0,0], [[0,2,1], [0,3,2]], process=False)
        material = trimesh.visual.material.PBRMaterial(
            name=name, baseColorTexture=color, metallicRoughnessTexture=Image.fromarray(packed // divisor),
            metallicFactor=0., roughnessFactor=.5*divisor)
        mesh.visual = trimesh.visual.TextureVisuals(
            uv=[[0,1], [1,1], [1,0], [0,0]], material=material)
        scene.add_geometry(mesh, node_name=name, geom_name=name)
    return scene.export(file_type='glb', include_normals=True)


if __name__ == '__main__':
    path = Path('artifacts/beta/yard-ramp-001/yard-ramp-001.glb')
    raw = build()
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        path.write_bytes(raw)
    if path.read_bytes() != raw:
        raise SystemExit('Existing ramp differs')
    print(len(raw), hashlib.sha256(raw).hexdigest())
