"""A pair of freestanding warning flags for a bidirectional robot lane."""
from pathlib import Path
import hashlib

import numpy as np
from PIL import Image, ImageDraw
import trimesh


def build():
    image = Image.new("RGB", (320, 160), (245, 171, 16))
    draw = ImageDraw.Draw(image)
    for x in range(-160, 320, 80):
        draw.polygon([(x, 0), (x+40, 0), (x+200, 160), (x+160, 160)], fill=(26, 31, 38))
    draw.rectangle((0, 0, 319, 159), outline=(255, 227, 133), width=6)
    scene = trimesh.Scene()
    for name, x, both in [('warning', -.24, True), ('control', .24, False)]:
        corners = np.array([[-.16, -.08, 0], [.16, -.08, 0], [.16, .08, 0], [-.16, .08, 0]])
        sheet = trimesh.Trimesh(corners + [x, 1., 0], [[0, 1, 2], [0, 2, 3]], process=False)
        mat = trimesh.visual.material.PBRMaterial(
            name=name, doubleSided=both, baseColorTexture=image, metallicFactor=0., roughnessFactor=.75)
        sheet.visual = trimesh.visual.TextureVisuals(uv=[[0, 0], [1, 0], [1, 1], [0, 1]], material=mat)
        scene.add_geometry(sheet, node_name=name, geom_name=name)
        post = trimesh.creation.box(extents=[.02, 1.1, .02])
        post.apply_translation([x-.17, .55, 0])
        scene.add_geometry(post, node_name=name+'post', geom_name=name+'post')
    return scene.export(file_type='glb', include_normals=True)


if __name__ == '__main__':
    path = Path('artifacts/beta/yard-flags-001/yard-flags-001.glb')
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = build()
    if not path.exists():
        path.write_bytes(raw)
    if path.read_bytes() != raw:
        raise SystemExit('Existing file differs')
    print(len(raw), hashlib.sha256(raw).hexdigest())
