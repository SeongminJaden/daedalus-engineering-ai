"""Check every OBJ point in the range-gate-001 delivery against the nominal scan."""
from collections import Counter
import sys
from zipfile import ZipFile


def check(text):
    # Coordinates in mm. Only the raw row at Z=50 contains the raised return.
    expected = Counter((x, 0, z) for x in (-20, -10, 10, 20) for z in (0, 50))
    expected[0, 30, 50] = 1
    vertices = []
    actual = Counter()
    for line in text.splitlines():
        fields = line.partition('#')[0].split()
        if fields[:1] == ['v']:
            if len(fields) < 4:
                raise ValueError('Missing vertex coordinates')
            vertices.append(tuple(round(float(x) * 1000, 4) for x in fields[1:4]))
        elif fields[:1] == ['p']:
            if len(fields) < 2:
                raise ValueError('Empty point record')
            for token in fields[1:]:
                i = int(token)
                if not 0 < abs(i) <= len(vertices):
                    raise ValueError('Invalid point index')
                actual[vertices[i - 1 if i > 0 else i]] += 1
    print('Extra points (mm)', dict(actual - expected))
    print('Missing points (mm)', dict(expected - actual))
    return actual == expected


if __name__ == '__main__':
    with ZipFile(sys.argv[1]) as archive:
        obj, = [name for name in archive.namelist() if name.endswith('.obj')]
        sys.exit(0 if check(archive.read(obj).decode('utf-8-sig')) else 1)
