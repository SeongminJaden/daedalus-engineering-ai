"""Compare inherited and baked reflection of a single-sided gripper marker."""
from hashlib import sha256
from pathlib import Path

import numpy as np
import trimesh

from scripts.prepare_animated_slide import encode, parse


def build():
    xy = np.array([[-20, -12], [20, -12], [20, 4], [12, 12], [-20, 12]])
    vertices = np.column_stack([xy, np.zeros(len(xy))]) / 1000
    faces = np.array([[0, 1, 2], [0, 2, 3], [0, 3, 4]])
    scene = trimesh.Scene()
    for name, xyz, indices in [('inherited', vertices, faces),
                               ('baked', vertices * [-1, 1, 1], faces[:, ::-1])]:
        scene.add_geometry(trimesh.Trimesh(xyz, indices, process=False),
                           node_name=name, geom_name=name)
    doc, data = parse(scene.export(file_type='glb', include_normals=True))
    doc['materials'] = [dict(doubleSided=False, pbrMetallicRoughness=dict(
        baseColorFactor=[1., .4, .05, 1.], metallicFactor=0., roughnessFactor=1.))]
    for mesh in doc['meshes']:
        mesh['primitives'][0]['material'] = 0
    meshes = {m['name']: i for i, m in enumerate(doc['meshes'])}
    doc['nodes'] = [
        dict(name='mount', translation=[-.03, 0, 0], scale=[-1, 1, 1], children=[1]),
        dict(name='inherited', mesh=meshes['inherited']),
        dict(name='baked', translation=[.03, 0, 0], mesh=meshes['baked']),
    ]
    doc['scenes'] = [dict(nodes=[0, 2])]
    return encode(doc, data)


if __name__ == '__main__':
    path = Path('artifacts/beta/jaw-tab-001/jaw-tab-001.glb')
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = build()
    if not path.exists():
        path.write_bytes(raw)
    if path.read_bytes() != raw:
        raise SystemExit('Existing jaw tab differs')
    print(len(raw), sha256(raw).hexdigest())
