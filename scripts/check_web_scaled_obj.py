"""Replay the 48 radial measurements on the archived scaled workcell."""
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import sys
from zipfile import ZipFile

import numpy as np
from PIL import Image

from scripts.prepare_web_textured_bank import accessor

from scripts.screen_web_transform_hierarchy import (
    CHILD, NAME, PARENT, SCALE, first_hit, parse, scene,
)


def check(source, archive):
    blob = source.read_bytes()
    if sha256(blob).hexdigest() != 'd8680210d09c893ae8232d57afb6d43f3078da2a09d0c76d255da3eb0872e1f7':
        raise ValueError('Unexpected source')
    if sha256(archive.read_bytes()).hexdigest() != '476f2af364514be98b3aec09275776233ed488cf663effbba0d4806eb0816185':
        raise ValueError('Unexpected OBJ archive')
    p, f = scene.scene_parts(blob)[NAME]
    doc, data = parse(blob)
    mount, = [n for n in doc['nodes'] if n.get('name') == 'synthetic-scaled-fixture']
    pivot = np.array(mount['translation'])
    with ZipFile(archive) as z:
        obj = '\n' + z.read('web-scaled-fixture-001.obj').decode()
    before, block = obj.split('\no ' + NAME + '\n')
    lines = block.split('\no ', 1)[0].splitlines()
    q = np.array([s.split()[1:4] for s in lines if s.startswith('v ')], float)
    g = np.array([[int(c.split('/')[0]) for c in s.split()[1:]]
                  for s in lines if s.startswith('f ')]) - before.count('\nv ') - 1
    np.testing.assert_array_equal(f, g)
    np.testing.assert_allclose(p, q, rtol=0, atol=1e-6)
    node, = [n for n in doc['nodes'] if n.get('name') == NAME]
    prim, = doc['meshes'][node['mesh']]['primitives']
    uv = accessor(doc, data, prim['attributes']['TEXCOORD_0'], 5126, 'VEC2', 2, '<f4')
    mat = doc['materials'][prim['material']]
    tex = mat['pbrMetallicRoughness']['baseColorTexture']['index']
    view = doc['bufferViews'][doc['images'][doc['textures'][tex]['source']]['bufferView']]
    start = view.get('byteOffset', 0)
    image = Image.open(BytesIO(data[start:start + view['byteLength']])).convert('RGBA')
    with ZipFile(archive) as z:
        mtl = z.read('web-scaled-fixture-001.mtl').decode()
        material = mtl.split('newmtl ' + mat['name'] + '\n')[1].split('newmtl ')[0]
        path, = [s[7:] for s in material.splitlines() if s.startswith('map_Kd ')]
        np.testing.assert_array_equal(image, Image.open(BytesIO(z.read(path))).convert('RGBA'))
    if [s for s in lines if s.startswith('usemtl ')] != ['usemtl ' + mat['name']]:
        raise ValueError('Unexpected material binding')
    vt = np.array([s.split()[1:3] for s in obj.splitlines() if s.startswith('vt ')], float)
    corners = np.array([[int(c.split('/')[1]) for c in s.split()[1:]]
                        for s in lines if s.startswith('f ')]) - 1
    if corners.min() < 0:
        raise ValueError('Expected positive OBJ texture indices')
    vt[:, 1] = 1 - vt[:, 1]
    error = np.abs(vt[corners] - uv[f]) * image.size
    np.testing.assert_allclose(error, 0, atol=.001)
    transform = PARENT.as_matrix() @ np.diag(SCALE) @ CHILD.as_matrix()
    errors = []
    for depth in (-.015, 0., .015):
        origin = pivot + transform @ [0., depth, 0.]
        for angle in np.arange(16)*np.pi/8:
            ray = transform @ [np.cos(angle), 0., np.sin(angle)]
            ray /= np.linalg.norm(ray)
            errors.append(abs(first_hit(p[f], origin, ray) - first_hit(q[g], origin, ray)))
    if not np.isfinite(errors).all():
        raise ValueError('Missing radial hit')
    return dict(corners=corners.size, max_uv_texels=float(error.max()), image=image.size,
                rays=len(errors), max_radial_um=max(errors)*1e6,
                max_vertex_um=float(np.linalg.norm(p-q, axis=1).max()*1e6))


if __name__ == '__main__':
    print(check(Path(sys.argv[1]), Path(sys.argv[2])))
