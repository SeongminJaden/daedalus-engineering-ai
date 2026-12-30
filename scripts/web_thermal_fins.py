"""Synthetic false-color inspection of two eight-fin heat sinks."""
from pathlib import Path
import hashlib

import trimesh

from scripts.prepare_animated_slide import encode, parse


def build():
    scene = trimesh.Scene()
    for name, x in [('scaled', -.05), ('baked', .05)]:
        fins = []
        for i, red in enumerate([64, 128, 160, 224, 240, 192, 144, 96]):
            fin = trimesh.creation.box(extents=[.008, .06, .018])
            fin.apply_translation([x + (i-3.5)*.01, 0, 0])
            fin.visual.vertex_colors = ([red, 100, 80, 255] if name == 'scaled'
                                        else [red//2, 100, 20, 255])
            fins.append(fin)
        scene.add_geometry(trimesh.util.concatenate(fins), node_name=name, geom_name=name)
    doc, data = parse(scene.export(file_type='glb', include_normals=True))
    doc['materials'] = []
    for mesh in doc['meshes']:
        factor = [.5, 1., .25, 1.] if mesh['name'] == 'scaled' else [1.]*4
        mesh['primitives'][0]['material'] = len(doc['materials'])
        doc['materials'].append(dict(name=mesh['name'], pbrMetallicRoughness=dict(
            baseColorFactor=factor, metallicFactor=0., roughnessFactor=1.)))
    return encode(doc, data)


if __name__ == '__main__':
    path = Path('artifacts/beta/thermal-fins-001/thermal-fins-001.glb')
    raw = build()
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        path.write_bytes(raw)
    if path.read_bytes() != raw:
        raise SystemExit('Existing fins differ')
    print(len(raw), hashlib.sha256(raw).hexdigest())
