"""Replay full-depth pin gaps on the pinned WEB packed workcell archive."""
import hashlib
import json
from pathlib import Path
import sys
from zipfile import ZipFile

import numpy as np

from scripts.compare_complex_bore_return import load, mesh_at
from scripts.screen_complex_pin_ellipse import ANGLES, AZIMUTHS
from scripts.screen_workcell_tilted_bores import profile

SOURCE = '60625af9935ae65b65e7641bbbb306b2d9b25946c3a8f83a5f8c47f399e2be50'
OUTPUT = 'f89ca17307e79313d5b40e92f59cc0e5be36a280a5163bf0cd55a9b6514dc6e5'


def clearance(vertices, faces, center, tilt, azimuth):
    """Minimum gap to a long 19.96 mm cylinder about the specified axis, in µm."""
    t, a = np.deg2rad([tilt, azimuth])
    basis = [[np.cos(t)*np.cos(a), -np.sin(a)], [-np.sin(t), 0],
             [np.cos(t)*np.sin(a), np.cos(a)]]
    tri = ((vertices - center) @ basis)[faces]
    # A separating line through the origin excludes an interior axis hit.
    if not (np.einsum('ijk,ik->ij', tri, tri.mean(axis=1)) > 0).all():
        raise ValueError('Cannot certify axis outside every projected triangle')
    start = tri.reshape(-1, 2)
    delta = np.roll(tri, -1, axis=1).reshape(-1, 2) - start
    length2 = np.einsum('ij,ij->i', delta, delta)
    dot = np.einsum('ij,ij->i', start, delta)
    u = np.divide(-dot, length2, out=np.zeros_like(dot), where=length2 > 0)
    closest = start + np.clip(u, 0, 1)[:, None]*delta
    return float((np.linalg.norm(closest, axis=1).min() - .00998)*1e6)


def geometry(archive, model, name):
    # These exact USDA layers are in metres with identity bushing transforms.
    block = model.split('def Xform "' + name.replace('-', '') + '" (')[1].split('}')[0]
    layer = archive.read(block.split('@./')[1].split('@')[0]).decode()

    def array(key):
        data = layer.split(' '+key+' = [')[1].split(']')[0]
        return np.fromstring(data.replace('(', '').replace(')', ''), sep=',').reshape(-1, 3)

    return array('points').astype(np.float32).astype(float), array('faceVertexIndices').astype(int)


def compare(source, output):
    if [hashlib.sha256(p.read_bytes()).hexdigest() for p in (source, output)] != [SOURCE, OUTPUT]:
        raise ValueError('Requires the registered GLB and WEB USDZ')
    scene = load(source.read_bytes())
    names = sorted(n for n in scene.graph.nodes_geometry if n.startswith('bushing-'))
    rows = []
    with ZipFile(output) as archive:
        model = archive.read('model.usda').decode()
        for name in names:
            mesh = mesh_at(scene, name)
            center = mesh.bounds.mean(axis=0)
            v, f = geometry(archive, model, name)
            if not np.array_equal(f, mesh.faces):
                raise ValueError('Changed connectivity')
            bound = np.linalg.norm(v-mesh.vertices, axis=1).max()*1e6
            mid = profile(mesh, center[[0, 2]], center[1])
            if mid is None:
                raise ValueError('No independent midsection')
            for tilt in ANGLES:
                for az in AZIMUTHS if tilt else (0.,):
                    before = clearance(mesh.vertices, f, center, tilt, az)
                    after = clearance(v, f, center, tilt, az)
                    if abs(after-before) > bound + 1e-8:
                        raise ValueError('Gap change exceeds vertex displacement')
                    rows.append(dict(node=name, tilt=tilt, azimuth=az, source_um=before,
                                     output_um=after, bound_um=float(bound),
                                     mid_um=(mid[0]-.00998)*1e6))
    return rows


if __name__ == '__main__':
    print(json.dumps(compare(Path(sys.argv[1]), Path(sys.argv[2])), allow_nan=False))
