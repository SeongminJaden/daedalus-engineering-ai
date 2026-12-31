"""Ribbed gripper pads with explicit tangents and a baked normal-strength control."""
from pathlib import Path

import numpy as np
from PIL import Image
import trimesh

from scripts.prepare_animated_slide import encode, parse


def build():
    scene = trimesh.Scene()
    for name, x, amplitude in [('full', -.06, 153), ('reduced', 0., 153), ('baked', .06, 51)]:
        # Six periods of alternating slopes. Preserve Z when baking XY scale.
        pixels = np.empty((32, 96, 3), dtype=np.uint8)
        pixels[:, :, 0] = (255 + amplitude * np.where(np.arange(96) % 16 < 8, 1, -1)) // 2
        pixels[:, :, 1:] = [128, 230]
        material = trimesh.visual.material.PBRMaterial(
            name=name, metallicFactor=0., roughnessFactor=.7,
            normalTexture=Image.fromarray(pixels))
        corners = np.array([[-24, -8, 0], [24, -8, 0], [24, 8, 0], [-24, 8, 0]])
        mesh = trimesh.Trimesh(corners / 1000 + [x, 0, 0], [[0, 1, 2], [0, 2, 3]], process=False)
        mesh.visual = trimesh.visual.TextureVisuals(
            uv=[[0, 0], [1, 0], [1, 1], [0, 1]], material=material)
        scene.add_geometry(mesh, node_name=name, geom_name=name)
    doc, data = parse(scene.export(file_type='glb', include_normals=True))
    tangents = np.tile(np.array([1, 0, 0, -1], dtype='<f4'), (4, 1))
    for mesh in doc['meshes']:
        prim, = mesh['primitives']
        prim['attributes']['TANGENT'] = len(doc['accessors'])
        if mesh['name'] == 'reduced':
            doc['materials'][prim['material']]['normalTexture']['scale'] = 1/3
    doc['accessors'].append(dict(bufferView=len(doc['bufferViews']), componentType=5126,
                                 count=4, type='VEC4'))
    doc['bufferViews'].append(dict(buffer=0, byteOffset=len(data),
                                   byteLength=tangents.nbytes, target=34962))
    data += tangents.tobytes()
    doc['buffers'][0]['byteLength'] = len(data)
    return encode(doc, data)


if __name__ == '__main__':
    path = Path('artifacts/beta/grip-finish-001/grip-finish-001.glb')
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = build()
    if not path.exists():
        path.write_bytes(raw)
    assert path.read_bytes() == raw
