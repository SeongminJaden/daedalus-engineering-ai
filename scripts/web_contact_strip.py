"""Paired fixture strips with an 80 µm local shim and interleaved normals."""
from pathlib import Path


import numpy as np

from scripts.prepare_animated_slide import encode


def build():
    data = bytearray()
    views, accessors, nodes, meshes = [], [], [], []

    def view(array, **fields):
        views.append(dict(buffer=0, byteOffset=len(data), byteLength=array.nbytes, **fields))
        data.extend(array.tobytes())
        data.extend(bytes(-len(data) % 4))
        return len(views)-1

    # Nine adjacent 10 x 20 mm contact faces. Only face six is shimmed.
    base = np.array([[x+u, v, 0] for x in range(-40, 41, 10)
                     for u, v in [(-5, -10), (5, -10), (5, 10), (-5, 10)]], '<f4') / 1000
    ids = np.arange(24, 28, dtype='<u2')
    raised = base.copy()
    raised[ids, 2] = .00008
    faces = np.array([[4*i+j for j in (0, 1, 2, 0, 2, 3)] for i in range(9)], '<u2')
    accessors.append(dict(bufferView=view(faces, target=34963), componentType=5123,
                          count=faces.size, type='SCALAR'))
    for i, name in enumerate(('sparse', 'dense')):
        records = np.zeros((36, 6), '<f4')
        records[:, 2] = 1
        records[:, 3:] = raised if i else base
        common = dict(bufferView=view(records, byteStride=24, target=34962),
                      componentType=5126, count=36, type='VEC3')
        pos = dict(common, byteOffset=12, min=raised.min(0).tolist(), max=raised.max(0).tolist())
        if not i:
            pos['sparse'] = dict(count=4, indices=dict(bufferView=view(ids), componentType=5123),
                                 values=dict(bufferView=view(raised[ids])))
        attrs = dict(NORMAL=len(accessors), POSITION=len(accessors)+1)
        accessors.extend([common, pos])
        meshes.append(dict(name=name, primitives=[dict(attributes=attrs, indices=0)]))
        nodes.append(dict(name=name, mesh=i, translation=[0, .03*i, 0]))
    return encode(dict(asset=dict(version='2.0'), scene=0, scenes=[dict(nodes=[0, 1])],
                       nodes=nodes, meshes=meshes, accessors=accessors, bufferViews=views,
                       buffers=[dict(byteLength=len(data))]), bytes(data))


if __name__ == '__main__':
    path = Path('artifacts/beta/contact-strip-001/contact-strip-001.glb')
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = build()
    if not path.exists():
        path.write_bytes(raw)
    assert path.read_bytes() == raw
