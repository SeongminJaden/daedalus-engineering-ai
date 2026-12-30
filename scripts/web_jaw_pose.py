"""Compare static glTF mesh weights with an independently positioned jaw pair."""
import hashlib
from pathlib import Path

import numpy as np
import trimesh

from scripts.prepare_animated_slide import encode, parse


def build():
    scene = trimesh.Scene()
    for name, center, gap in [('weighted', -.03, .020), ('baked', .03, .012)]:
        jaws = []
        for sign in (-1, 1):
            jaw = trimesh.creation.box(extents=[.006, .03, .012])
            jaw.apply_translation([center + sign*(gap/2 + .003), 0, 0])
            jaws.append(jaw)
        scene.add_geometry(trimesh.util.concatenate(jaws), node_name=name, geom_name=name)
    doc, data = parse(scene.export(file_type='glb'))
    mesh, = [m for m in doc['meshes'] if m['name'] == 'weighted']
    prim, = mesh['primitives']
    pos = doc['accessors'][prim['attributes']['POSITION']]
    view = doc['bufferViews'][pos['bufferView']]
    xyz = np.frombuffer(data, '<f4', count=3*pos['count'], offset=view['byteOffset']).reshape(-1, 3)
    delta = np.zeros_like(xyz)
    delta[:, 0] = np.where(xyz[:, 0] < -.03, .004, -.004)
    mesh['weights'] = [1.]
    prim['targets'] = [{'POSITION': len(doc['accessors'])}]
    doc['accessors'].append(dict(bufferView=len(doc['bufferViews']), componentType=5126,
                                 count=len(delta), type='VEC3', min=delta.min(0).tolist(),
                                 max=delta.max(0).tolist()))
    doc['bufferViews'].append(dict(buffer=0, byteOffset=len(data), byteLength=delta.nbytes,
                                   target=34962))
    data += delta.tobytes()
    doc['buffers'][0]['byteLength'] = len(data)
    return encode(doc, data)


def apertures(vertices_mm):
    """Measure the two inner face gaps on the known four rectangular jaws."""
    points = np.asarray(vertices_mm)
    if points.ndim != 2 or points.shape[1] != 3 or not np.isfinite(points).all():
        raise ValueError('Invalid jaw positions')
    result = []
    for center in (-30, 30):
        x = points[:, 0] - center
        inner = x[np.abs(x) < 20]
        if not (np.any(inner < 0) and np.any(inner > 0)):
            raise ValueError('Missing jaw')
        result.append(inner[inner > 0].min() - inner[inner < 0].max())
    return result


if __name__ == '__main__':
    path = Path('artifacts/beta/jaw-pose-001/jaw-pose-001.glb')
    raw = build()
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        path.write_bytes(raw)
    if path.read_bytes() != raw:
        raise SystemExit('Existing pose differs')
    print(len(raw), hashlib.sha256(raw).hexdigest())
