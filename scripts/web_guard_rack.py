"""Compare GPU instance translations with ordinary mesh reuse on two guard panels."""
import hashlib
from pathlib import Path
import struct

import numpy as np
import trimesh

from scripts.prepare_animated_slide import encode, parse
from scripts.prepare_web_textured_bank import accessor

EXT = 'EXT_mesh_gpu_instancing'


def build():
    bar = trimesh.creation.box(extents=[.010, .250, .012])
    doc, data = parse(bar.export(file_type='glb'))
    offsets = np.zeros((9, 3), dtype='<f4')
    offsets[:, 0] = np.arange(-4, 5) * .05
    doc['bufferViews'].append(dict(buffer=0, byteOffset=len(data), byteLength=offsets.nbytes,
                                   target=34962))
    doc['accessors'].append(dict(bufferView=len(doc['bufferViews'])-1, componentType=5126,
                                 count=9, type='VEC3'))
    data += offsets.tobytes()
    doc['buffers'][0]['byteLength'] = len(data)
    doc['extensionsRequired'] = doc['extensionsUsed'] = [EXT]
    doc['nodes'] = [dict(name='instanced', mesh=0, translation=[0, 0, -.15],
                         extensions={EXT: dict(attributes=dict(TRANSLATION=len(doc['accessors'])-1))})]
    for i, (x, _, _) in enumerate(offsets):
        doc['nodes'].append(dict(name=f'control-{i}', mesh=0, translation=[float(x), 0, .15]))
    doc['scenes'] = [dict(nodes=list(range(10)))]
    return encode(doc, data)


def source_centers(raw):
    doc, data = parse(raw)
    node, *controls = doc['nodes']
    index = node['extensions'][EXT]['attributes']['TRANSLATION']
    xyz = accessor(doc, data, index, 5126, 'VEC3', 3, '<f4')
    return np.vstack((xyz + node['translation'], [n['translation'] for n in controls])) * 1000


def read_bars(raw):
    """Recover X intervals from binary STL in mm using the WEB (x, -z, y) axes."""
    count, = struct.unpack_from('<I', raw, 80)
    if len(raw) != 84 + 50 * count:
        raise ValueError('Expected binary STL')
    xyz = np.array([struct.unpack_from('<9f', raw, 96+i*50) for i in range(count)]).reshape(-1, 3)
    for name, y in [('instanced', 150), ('control', -150)]:
        points = xyz[np.abs(xyz[:, 1]-y) < 7]
        edges = np.unique(points[:, 0]).reshape(-1, 2)
        print(name, len(points)//3, 'triangles, X intervals in mm', edges.tolist())


if __name__ == '__main__':
    import sys
    if len(sys.argv) == 2:
        read_bars(Path(sys.argv[1]).read_bytes())
    else:
        path = Path('artifacts/beta/guard-rack-001/guard-rack-001.glb')
        path.parent.mkdir(parents=True, exist_ok=True)
        raw = build()
        if not path.exists():
            path.write_bytes(raw)
        if path.read_bytes() != raw:
            raise SystemExit('Existing guard differs')
        print(len(raw), hashlib.sha256(raw).hexdigest(), source_centers(raw))
