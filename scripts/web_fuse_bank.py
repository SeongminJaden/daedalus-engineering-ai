"""Four synthetic blade fuses with repeated versus unique material names."""
from hashlib import sha256
from pathlib import Path

import trimesh

from scripts.prepare_animated_slide import encode, parse


def build():
    scene = trimesh.Scene()
    blades = []
    for row, y in [('shared', .016), ('unique', -.016)]:
        for side, x in [('left', -.012), ('right', .012)]:
            name = row + '_' + side
            cap = trimesh.creation.box(extents=[.018, .012, .005])
            cap.apply_translation([x, y, 0])
            scene.add_geometry(cap, node_name=name, geom_name=name)
            for dx in [-.005, .005]:
                blade = trimesh.creation.box(extents=[.004, .009, .0008])
                blade.apply_translation([x + dx, y - .0105, 0])
                blades.append(blade)
    scene.add_geometry(trimesh.util.concatenate(blades), node_name='blades', geom_name='blades')
    doc, data = parse(scene.export(file_type='glb'))
    doc['materials'] = []
    for mesh in doc['meshes']:
        name = mesh['name']
        rgb = [1, 0, 0] if name.endswith('left') else [0, 0, 1]
        if name == 'blades':
            rgb = [.6, .6, .6]
        mesh['primitives'][0]['material'] = len(doc['materials'])
        doc['materials'].append(dict(name='cap' if name.startswith('shared') else name,
                                     pbrMetallicRoughness=dict(baseColorFactor=rgb + [1],
                                                               metallicFactor=0., roughnessFactor=.7)))
    return encode(doc, data)


if __name__ == '__main__':
    path = Path('artifacts/beta/fuse-bank-001/fuse-bank-001.glb')
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = build()
    if not path.exists():
        path.write_bytes(raw)
    if path.read_bytes() != raw:
        raise SystemExit('Existing bank differs')
    print(len(raw), sha256(raw).hexdigest())
