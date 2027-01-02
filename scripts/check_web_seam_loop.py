"""Run python3 verify.txt beside seam-loop-001.zip. No dependencies."""
from collections import Counter
from math import dist
from zipfile import ZipFile


def edge(a, b):
    return tuple(sorted((a, b)))


def check(text):
    vertices, edges = [], Counter()
    for line in text.splitlines():
        fields = line.split()
        if fields[:1] == ['v']:
            vertices.append(tuple(round(float(x)*1000, 4) for x in fields[1:4]))
        if fields[:1] == ['l']:
            ids = [int(x.split('/')[0]) for x in fields[1:]]
            if 0 in ids:
                raise ValueError('OBJ indices cannot be zero')
            points = [vertices[i-1 if i > 0 else i] for i in ids]
            edges.update(edge(a, b) for a, b in zip(points, points[1:]))
    expected = Counter()
    for x, name in [(-100, 'loop'), (0, 'strip'), (100, 'pairs')]:
        corners = [(x+u, v, 1) for u, v in [(-30,-20),(30,-20),(30,20),(-30,20)]]
        target = Counter(edge(a,b) for a,b in zip(corners, corners[1:]+corners[:1]))
        expected.update(target)
        found = edges & target
        print(name, sum(found.values()), 'of 4 edges,',
              sum(dist(*e) for e in found), 'of 200 mm')
    return edges == expected


if __name__ == '__main__':
    with ZipFile('seam-loop-001.zip') as archive:
        obj = archive.read('seam-loop-001.obj').decode()
    raise SystemExit(0 if check(obj) else 1)
