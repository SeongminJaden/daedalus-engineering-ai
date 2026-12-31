"""Midplane profile errors for a synthetic 100 x 60 x 8 mm locating plate."""
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import sys

import numpy as np
import trimesh


def source():
    import build123d as cad

    with cad.BuildPart() as plate:
        cad.Box(100, 60, 8)
        cad.fillet(plate.edges().filter_by(cad.Axis.Z), radius=6)
        with cad.Locations((-25, 0), (25, 0)):
            cad.Hole(radius=4)
    expected = 8*(6000 - (4-np.pi)*36 - 32*np.pi)
    if abs(plate.part.volume-expected) > 1e-5:
        raise ValueError('Unexpected CAD volume')
    vertices, faces = plate.part.tessellate(.001, .05)
    mesh = trimesh.Trimesh(np.array([tuple(v) for v in vertices])/1000, faces)
    return mesh.export(file_type='glb')


def radial_error(segments, radius):
    """Worst absolute error including the closest point inside each chord."""
    if not len(segments):
        raise ValueError("Missing section")
    a, b = segments.transpose(1, 0, 2)
    d = b-a
    t = -(a*d).sum(axis=1)/(d*d).sum(axis=1)
    closest = a + np.clip(t, 0, 1)[:, None]*d
    return max(radius-np.linalg.norm(closest, axis=1).min(),
               np.linalg.norm(segments, axis=2).max()-radius)


def measure(mesh):
    """Use the fixed CAD frame in metres. Return six profile errors in µm."""
    section = trimesh.intersections.mesh_plane(mesh, [0, 0, 1], [0, 0, 0])
    xy = section[:, :, :2]*1000
    xy = xy[np.linalg.norm(xy[:, 1]-xy[:, 0], axis=1) > 1e-9]
    errors = []
    for x in (-25, 25):
        local = xy-[x, 0]
        bore = local[(np.linalg.norm(local, axis=2) < 5).all(axis=1)]
        errors.append(radial_error(bore, 4))
    for sx in (-1, 1):
        for sy in (-1, 1):
            local = xy*[sx, sy]-[44, 24]
            arc = local[(local >= -1e-5).all(axis=(1, 2))]
            errors.append(radial_error(arc, 6))
    return np.array(errors)*1000


if __name__ == '__main__':
    if len(sys.argv) == 2:
        plate = trimesh.load_mesh(sys.argv[1])
        if not plate.is_volume or plate.euler_number != -2:
            raise ValueError("Expected a closed two-bore plate")
        np.testing.assert_allclose(plate.extents, [100, 8, 60], atol=.001, rtol=0)
        plate.vertices = plate.vertices[:, [0, 2, 1]]*[.001, .001, -.001]
        print("STL profile errors in µm", measure(plate))
        sys.exit()
    raw = source()
    mesh = trimesh.load_scene(BytesIO(raw), file_type='glb', process=False).to_mesh()
    print(sha256(raw).hexdigest(), len(mesh.faces), measure(mesh))
    path = Path('artifacts/beta/fillet-plate-001/fillet-plate-001.glb')
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('xb') as output:
        output.write(raw)
