"""Check explicit optical density on every bound carousel face, not reader support."""
import json
import math
import struct
import sys
from pathlib import Path
from zipfile import ZipFile


def records(data):
    for line in data.decode('utf-8-sig').splitlines():
        fields = line.partition('#')[0].split()
        if fields:
            yield fields[0], ' '.join(fields[1:])


def check(source, delivery):
    raw = source.read_bytes()
    doc = json.loads(raw[20:20 + struct.unpack_from('<I', raw, 12)[0]])
    expected = {}
    for mesh in doc['meshes']:
        material = doc['materials'][mesh['primitives'][0]['material']]
        ext = material.get('extensions', {}).get('KHR_materials_ior', {})
        expected[mesh['name']] = ext.get('ior', 1.5)
    if expected != {'low': 1.33, 'reference': 1.5, 'high': 2.0}:
        raise ValueError('Expected the three original carousel standards')

    bindings = {name: set() for name in expected}
    name = material = library = None
    with ZipFile(delivery) as archive:
        obj, = [n for n in archive.namelist() if n.endswith('.obj')]
        for key, value in records(archive.read(obj)):
            if key == 'mtllib':
                library = value
            elif key == 'o':
                name = value
            elif key == 'usemtl':
                material = value
            elif key == 'f':
                bindings[name].add(material)
        indices = {}
        for key, value in records(archive.read(library)):
            if key == 'newmtl':
                if value in indices:
                    raise ValueError('Ambiguous material name')
                block = indices[value] = []
            elif key == 'Ni':
                block.append(float(value))

    passed = True
    for name, target in expected.items():
        values = [indices.get(m, []) for m in bindings[name]]
        ok = bool(values) and all(len(v) == 1 and math.isclose(v[0], target, abs_tol=1e-6)
                                  for v in values)
        print(name, 'PASS' if ok else 'FAIL', 'expected', target, 'bound Ni', values)
        passed &= ok
    return passed


if __name__ == '__main__':
    source, delivery = map(Path, sys.argv[1:])
    sys.exit(0 if check(source, delivery) else 1)
