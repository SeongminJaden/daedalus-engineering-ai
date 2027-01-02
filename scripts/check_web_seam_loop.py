"""Run python3 verify.txt beside seam-loop-001.zip. No dependencies."""
from math import dist
from zipfile import ZipFile


def edge(a, b):
    return tuple(sorted((a, b)))


def check(text):
    vertices, edges = [], []
    for line in text.splitlines():
        fields = line.partition('#')[0].split()
        if fields[:1] == ['v']:
            if len(fields) < 4:
                raise ValueError('Expected XYZ coordinates')
            vertices.append(tuple(round(float(x)*1000, 4) for x in fields[1:4]))
        if fields[:1] == ['l']:
            ids = [int(x.split('/')[0]) for x in fields[1:]]
            if len(ids) < 2:
                raise ValueError('Expected a line segment')
            if 0 in ids:
                raise ValueError('OBJ indices cannot be zero')
            points = [vertices[i-1 if i > 0 else i] for i in ids]
            edges.extend(edge(a, b) for a, b in zip(points, points[1:]))
    matched = 0
    valid = True
    for x, name in [(-100, 'loop'), (0, 'strip'), (100, 'pairs')]:
        corners = [(x+u, v, 1) for u, v in [(-30, -20), (30, -20), (30, 20), (-30, 20)]]
        complete = 0
        length = 0
        for a, b in zip(corners, corners[1:] + corners[:1]):
            lo, hi = edge(a, b)
            # Each side is axis-aligned, so its bounding box is the segment.
            pieces = sorted((u, v) for u, v in edges if u != v and
                            all(l <= i <= j <= h for l, i, j, h in zip(lo, u, v, hi)))
            matched += len(pieces)
            cursor = lo
            for u, v in pieces:
                if u != cursor:
                    break
                cursor = v
            else:
                if cursor == hi:
                    complete += 1
                    length += dist(lo, hi)
        print(name, complete, 'of 4 complete sides,', length, 'mm on complete sides')
        valid &= complete == 4
    return valid and matched == len(edges)


if __name__ == '__main__':
    with ZipFile('seam-loop-001.zip') as archive:
        obj = archive.read('seam-loop-001.obj').decode()
    raise SystemExit(0 if check(obj) else 1)
