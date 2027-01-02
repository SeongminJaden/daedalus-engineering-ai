"""Check every OBJ point in the range-gate-001 delivery against the nominal scan."""
from collections import Counter, defaultdict
import sys
from zipfile import ZipFile


def check(text):
    # Coordinates in mm. Only the raw row at Z=50 contains the raised return.
    expected = Counter((x, 0, z) for x in (-20, -10, 10, 20) for z in (0, 50))
    expected[0, 30, 50] = 1
    filtered = Counter({point: n for point, n in expected.items() if point[2] == 0})
    raw = expected - filtered
    rows = {'o': defaultdict(Counter), 'g': defaultdict(Counter)}
    active = {'o': [''], 'g': ['']}
    vertices = []
    actual = Counter()
    for line in text.splitlines():
        fields = line.partition('#')[0].split()
        if not fields:
            continue
        if fields[0] == 'o':
            active['o'] = [' '.join(fields[1:])]
        elif fields[0] == 'g':
            active['g'] = fields[1:] or ['']
        elif fields[0] == 'v':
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
                point = vertices[i - 1 if i > 0 else i]
                actual[point] += 1
                for kind, names in active.items():
                    for name in names:
                        rows[kind][name][point] += 1
    print('Extra points (mm)', dict(actual - expected))
    print('Missing points (mm)', dict(expected - actual))
    # An exporter may rename the scans or use groups within one object.
    separate = False
    for parts in rows.values():
        for label, target in [('Filtered', filtered), ('Raw', raw)]:
            if label in parts and parts[label] != target:
                print('Incorrect scan membership:', label)
                return False
        named = [points for name, points in parts.items() if name]
        if filtered in named and raw in named:
            separate = True
    if not separate:
        print('Missing distinct filtered and raw scans')
    return actual == expected and separate


if __name__ == '__main__':
    with ZipFile(sys.argv[1]) as archive:
        obj, = [name for name in archive.namelist() if name.endswith('.obj')]
        sys.exit(0 if check(archive.read(obj).decode('utf-8-sig')) else 1)
