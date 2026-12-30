"""Paired conveyor gates with one rigid joint and a baked reference."""
from hashlib import sha256
from pathlib import Path

import numpy as np
import trimesh

from scripts.prepare_animated_slide import encode, parse


def build():
    scene = trimesh.Scene()
    for name, x, z in [('gate', 0, -.04), ('rail', .04, -.04),
                       ('reference', .012, .04), ('fixed', .04, .04)]:
        box = trimesh.creation.box(extents=[.01, .03, .05])
        box.apply_translation([x, 0, z])
        scene.add_geometry(box, node_name=name, geom_name=name)
    doc, data = parse(scene.export(file_type='glb'))
    indices = {m['name']: i for i, m in enumerate(doc['meshes'])}
    doc['nodes'] = [dict(name=n, mesh=i) for n, i in indices.items()]
    doc['nodes'].append(dict(name='slider', translation=[.020, 0, 0]))
    doc['scenes'] = [dict(nodes=list(range(5)))]
    doc['nodes'][indices['gate']]['skin'] = 0
    attr = doc['meshes'][indices['gate']]['primitives'][0]['attributes']
    count = doc['accessors'][attr['POSITION']]['count']

    def append(values, kind, component):
        nonlocal data
        view = len(doc['bufferViews'])
        doc['bufferViews'].append(dict(buffer=0, byteOffset=len(data), byteLength=values.nbytes))
        doc['accessors'].append(dict(bufferView=view, componentType=component,
                                     count=len(values), type=kind))
        data += values.tobytes()
        return len(doc['accessors']) - 1

    attr['JOINTS_0'] = append(np.zeros((count, 4), 'u1'), 'VEC4', 5121)
    attr['WEIGHTS_0'] = append(np.tile(np.array([1, 0, 0, 0], '<f4'), (count, 1)), 'VEC4', 5126)
    inverse = np.eye(4, dtype='<f4')
    inverse[0, 3] = -.008
    doc['skins'] = [dict(joints=[4], inverseBindMatrices=append(
        inverse.T.reshape(1, 16), 'MAT4', 5126))]
    doc['buffers'][0]['byteLength'] = len(data)
    return encode(doc, data)


if __name__ == '__main__':
    path = Path('artifacts/beta/diverter-001/diverter-001.glb')
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = build()
    if not path.exists():
        path.write_bytes(raw)
    if path.read_bytes() != raw:
        raise SystemExit('Existing diverter differs')
    print(len(raw), sha256(raw).hexdigest())
