"""Two flow indicators using the same right-hand tile of a pipe marking atlas."""
from pathlib import Path
import hashlib

import numpy as np
from PIL import Image, ImageDraw
import trimesh

from scripts.prepare_animated_slide import encode, parse

EXT = 'KHR_texture_transform'


def build():
    tile = Image.new('RGB', (128, 64), (25, 46, 68))
    draw = ImageDraw.Draw(tile)
    draw.polygon([(9, 24), (80, 24), (80, 8), (119, 32),
                  (80, 56), (80, 40), (9, 40)], fill=(246, 198, 39))
    image = Image.new('RGB', (256, 64))
    image.paste(tile.transpose(Image.Transpose.FLIP_LEFT_RIGHT))
    image.paste(tile, (128, 0))
    scene = trimesh.Scene()
    for name, y, u in [('atlas', .04, 0.), ('baked', -.04, .5)]:
        corners = np.array([[-.064, -.032, 0], [.064, -.032, 0],
                            [.064, .032, 0], [-.064, .032, 0]])
        plate = trimesh.Trimesh(corners + [0, y, 0], [[0, 1, 2], [0, 2, 3]], process=False)
        mat = trimesh.visual.material.PBRMaterial(name=name, baseColorTexture=image,
                                                  metallicFactor=0., roughnessFactor=.8)
        plate.visual = trimesh.visual.TextureVisuals(
            uv=[[u, 0], [1, 0], [1, 1], [u, 1]], material=mat)
        scene.add_geometry(plate, node_name=name, geom_name=name)
    doc, binary = parse(scene.export(file_type='glb', include_normals=True))
    rows = {m['name']: m['pbrMetallicRoughness']['baseColorTexture'] for m in doc['materials']}
    rows['atlas']['extensions'] = {EXT: {'offset': [.5, 0], 'scale': [.5, 1]}}
    rows['baked']['index'] = rows['atlas']['index']
    doc['extensionsUsed'] = [EXT]
    doc['extensionsRequired'] = [EXT]
    return encode(doc, binary)


if __name__ == '__main__':
    raw = build()
    path = Path('artifacts/beta/flow-atlas-001/flow-atlas-001.glb')
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        path.write_bytes(raw)
    if path.read_bytes() != raw:
        raise SystemExit('Existing file differs')
    print(len(raw), hashlib.sha256(raw).hexdigest())
