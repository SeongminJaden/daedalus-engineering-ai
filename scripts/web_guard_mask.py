"""Two inspection guard strips with matched texture alpha and different mask factors."""
import hashlib
import io
from pathlib import Path

import numpy as np
from PIL import Image
import trimesh

from scripts.prepare_animated_slide import encode, parse
from scripts.screen_web_alpha_mask import coverage


def build():
    pixels = np.full((64, 256, 4), [245, 120, 25, 255], dtype=np.uint8)
    pixels[:, :, 3] = np.repeat([0, 160, 224, 255], 64)
    texture = Image.fromarray(pixels)
    scene = trimesh.Scene()
    back = trimesh.creation.box(extents=[.32, .16, .004])
    back.apply_translation([0, 0, -.012])
    back.visual = trimesh.visual.TextureVisuals(material=trimesh.visual.material.PBRMaterial(
        baseColorFactor=[18, 70, 170, 255], metallicFactor=0., roughnessFactor=.8))
    scene.add_geometry(back, node_name='back', geom_name='back')
    for name, y, alpha in [('unit', .04, 255), ('scaled', -.04, 178)]:
        corners = np.array([[-.16, -.04, 0], [.16, -.04, 0], [.16, .04, 0], [-.16, .04, 0]])
        strip = trimesh.Trimesh(corners + [0, y, 0], [[0, 1, 2], [0, 2, 3]], process=False)
        mat = trimesh.visual.material.PBRMaterial(
            name=name, baseColorTexture=texture, baseColorFactor=[255, 255, 255, alpha],
            metallicFactor=0., roughnessFactor=.8, alphaMode='MASK', alphaCutoff=.5)
        strip.visual = trimesh.visual.TextureVisuals(uv=[[0, 0], [1, 0], [1, 1], [0, 1]], material=mat)
        scene.add_geometry(strip, node_name=name, geom_name=name)
    doc, binary = parse(scene.export(file_type='glb', include_normals=True))
    rows = {m.get('name'): m['pbrMetallicRoughness'] for m in doc['materials']}
    rows['scaled']['baseColorFactor'][3] = .7
    rows['scaled']['baseColorTexture'] = rows['unit']['baseColorTexture']
    return encode(doc, binary)


def readout(blob):
    doc, binary = parse(blob)
    result = {}
    for mat in doc['materials']:
        if mat.get('name') not in ('unit', 'scaled'):
            continue
        pbr = mat['pbrMetallicRoughness']
        image = doc['textures'][pbr['baseColorTexture']['index']]['source']
        view = doc['bufferViews'][doc['images'][image]['bufferView']]
        start = view.get('byteOffset', 0)
        with Image.open(io.BytesIO(binary[start:start+view['byteLength']])) as img:
            alpha = np.asarray(img)[32, 32::64, 3] / 255.
        visible = coverage(alpha, mat['alphaMode'], mat['alphaCutoff'], pbr['baseColorFactor'][3])
        result[mat['name']] = ''.join(map(str, visible.astype(int)))
    return result


if __name__ == '__main__':
    data = build()
    path = Path('artifacts/beta/guard-mask-001/guard-mask-001.glb')
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        path.write_bytes(data)
    if path.read_bytes() != data:
        raise SystemExit('Source mismatch')
    print(len(data), hashlib.sha256(data).hexdigest(), readout(data))
