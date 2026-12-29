"""Compare WEB 615 triangle areas before and after Draco delivery."""
from pathlib import Path
import sys

import DracoPy
import numpy as np
import trimesh

from scripts.check_encoder_report import ROOT, parse, report


def audit(path):
    report(path)  # Pin both original files and verify accessor lengths.
    source = trimesh.load_scene(ROOT / 'encoder-disk-001.glb', process=False).to_mesh()
    doc, data = parse(path.read_bytes())
    primitive = doc['meshes'][0]['primitives'][0]
    ext = primitive['extensions']['KHR_draco_mesh_compression']
    view = doc['bufferViews'][ext['bufferView']]
    start = view.get('byteOffset', 0)
    decoded = DracoPy.decode(bytes(data[start:start + view['byteLength']]))
    mesh = trimesh.Trimesh(decoded.points, decoded.faces, process=False)
    for label, item in [('source', source), ('returned', mesh)]:
        a, b, c = item.triangles.transpose(1, 0, 2)
        zero = (np.cross(b - a, c - a) == 0).all(axis=1)
        np.testing.assert_array_equal(zero, item.area_faces == 0)
        print(label, len(zero), 'zero area', np.flatnonzero(zero).tolist())
        print('closed before filtering', item.is_watertight)
        for i in np.flatnonzero(zero):
            # Exact integer grid for the binary coordinates of this triangle.
            values = item.triangles[i]
            denominator = max(float(x).as_integer_ratio()[1] for x in values.flat)
            points = [[int(x * denominator) for x in row] for row in values]
            u, v = [[x-y for x, y in zip(row, points[0])] for row in points[1:]]
            if len(set(map(tuple, points))) != 3 or any(
                u[j]*v[j-1] != u[j-1]*v[j] for j in range(3)
            ):
                raise ValueError('Expected three distinct collinear vertices')
            print(i, item.faces[i].tolist(), 'mm', (values * 1000).tolist())
        item.update_faces(~zero)
        counts = np.bincount(item.edges_unique_inverse)
        print('boundary edges after filtering', int((counts == 1).sum()))


if __name__ == '__main__':
    audit(Path(sys.argv[1]))
