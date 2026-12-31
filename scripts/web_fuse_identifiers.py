"""USDZ sibling-name control with four distinct fuse addresses."""
from hashlib import sha256
from pathlib import Path

from scripts.web_fuse_bank import build, encode, parse


def source():
    doc, data = parse(build())
    for node, name in zip(doc['nodes'], ('F-1-12', 'F-11-2', 'F_1_12', 'F_11_2', 'blades'), strict=True):
        mesh = doc['meshes'][node['mesh']]
        material = doc['materials'][mesh['primitives'][0]['material']]
        material['name'] = mesh['name']
        node['name'] = name
    return encode(doc, data)


if __name__ == '__main__':
    path = Path('artifacts/beta/fuse-address-001/fuse-address-001.glb')
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = source()
    if not path.exists():
        path.write_bytes(raw)
    if path.read_bytes() != raw:
        raise SystemExit('Existing fixture differs')
    print(len(raw), sha256(raw).hexdigest())
