"""Run python3 verify.txt beside contact-strip-001.glb and contact-strip-001.zip."""
import json
from math import dist
from pathlib import Path
from struct import unpack_from
from zipfile import ZipFile


def compare(path):
    raw = path.read_bytes()
    end = 20 + unpack_from('<I', raw, 12)[0]
    doc = json.loads(raw[20:end])
    data = raw[end+8:]

    def offset(field):
        view = doc['bufferViews'][field['bufferView']]
        return view.get('byteOffset', 0) + field.get('byteOffset', 0)

    expected = {}
    for node in doc['nodes']:
        prim = doc['meshes'][node['mesh']]['primitives'][0]
        pos = doc['accessors'][prim['attributes']['POSITION']]
        stride = doc['bufferViews'][pos['bufferView']]['byteStride']
        points = [unpack_from('<3f', data, offset(pos)+i*stride) for i in range(pos['count'])]
        if 'sparse' in pos:
            patch = pos['sparse']
            for i in range(patch['count']):
                index = unpack_from('<H', data, offset(patch['indices'])+2*i)[0]
                points[index] = unpack_from('<3f', data, offset(patch['values'])+12*i)
        ix = doc['accessors'][prim['indices']]
        ids = unpack_from('<%dH' % ix['count'], data, offset(ix))
        expected[node['name']] = [(x, y+node['translation'][1], z)
                                  for x, y, z in (points[i] for i in ids)]

    with ZipFile(path.with_suffix('.zip')) as archive:
        lines = archive.read(path.stem+'.obj').decode().splitlines()
    vertices, actual = [], {}
    for line in lines:
        fields = line.split()
        if fields[:1] == ['o']:
            name = fields[1]
            actual[name] = []
        if fields[:1] == ['v']:
            vertices.append(tuple(map(float, fields[1:4])))
        if fields[:1] == ['f']:
            actual[name].extend(vertices[int(f.split('/')[0])-1] for f in fields[1:])

    for name, src in expected.items():
        out = actual[name]
        if len(src) != len(out):
            raise ValueError("Corner count changed")
        errors = [dist(a, b) for a, b in zip(src, out)]
        print(name, 'corners', len(src), 'over 1um', sum(e > 1e-6 for e in errors),
              'source/output peak mm', max(v[2] for v in src)*1000, max(v[2] for v in out)*1000,
              'collapsed triangles', sum(len(set(out[i:i+3])) < 3 for i in range(0, len(out), 3)))


if __name__ == '__main__':
    compare(Path('contact-strip-001.glb'))
