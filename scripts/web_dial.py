"""Synthetic quarter-turn dial and baked registration control for WEB OBJ."""
import hashlib
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
import trimesh

from scripts.prepare_animated_slide import encode, parse

EXT = 'KHR_texture_transform'


def build():
    image = Image.new('RGB', (256, 256), '#192435')
    draw = ImageDraw.Draw(image)
    draw.ellipse((10, 10, 246, 246), fill='#e4e6db', outline='#859099', width=7)
    for angle in range(0, 360, 15):
        direction = np.array([math.cos(math.radians(angle)), math.sin(math.radians(angle))])
        draw.line([tuple(128 + r * direction) for r in (94, 109)], fill='#192435', width=3)
    draw.line((128, 128, 169, 46), fill='#cf361b', width=10)
    draw.ellipse((119, 119, 137, 137), fill='#192435')
    scene = trimesh.Scene()
    for name, x, uv in [('rotated', -.06, [[0, 0], [1, 0], [1, 1], [0, 1]]),
                        ('baked', .06, [[0, 1], [0, 0], [1, 0], [1, 1]])]:
        corners = np.array([[-.05, -.05, 0], [.05, -.05, 0],
                            [.05, .05, 0], [-.05, .05, 0]])
        mesh = trimesh.Trimesh(corners + [x, 0, 0], [[0, 1, 2], [0, 2, 3]], process=False)
        mat = trimesh.visual.material.PBRMaterial(name=name, baseColorTexture=image,
                                                  metallicFactor=0., roughnessFactor=.8)
        mesh.visual = trimesh.visual.TextureVisuals(uv=uv, material=mat)
        scene.add_geometry(mesh, node_name=name, geom_name=name)
    doc, data = parse(scene.export(file_type='glb', include_normals=True))
    maps = {m['name']: m['pbrMetallicRoughness']['baseColorTexture'] for m in doc['materials']}
    maps['rotated']['extensions'] = {EXT: {'offset': [1, 0], 'rotation': math.pi / 2}}
    maps['baked']['index'] = maps['rotated']['index']
    doc['extensionsUsed'] = doc['extensionsRequired'] = [EXT]
    return encode(doc, data)


if __name__ == '__main__':
    path = Path('artifacts/beta/dial-001/dial-001.glb')
    raw = build()
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        path.write_bytes(raw)
    if path.read_bytes() != raw:
        raise SystemExit('Existing dial differs')
    print(len(raw), hashlib.sha256(raw).hexdigest())
