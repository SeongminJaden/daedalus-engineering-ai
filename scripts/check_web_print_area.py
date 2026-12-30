"""Compare the WEB printability count with source geometry in square mm."""
from hashlib import sha256
import io

import numpy as np
import trimesh

from scripts.workcell_separation import build


def audit():
    blob = build()
    if sha256(blob).hexdigest() != '8735fefa27577f51aba545664ae0e0422e8f6a7f0866a82aa2f2b04fa57daea4':
        raise ValueError('Unexpected source')
    scene = trimesh.load_scene(io.BytesIO(blob), file_type='glb', process=False)
    mesh = scene.to_mesh()
    points = mesh.triangles * 1000
    edges = np.linalg.norm(points - np.roll(points, 1, axis=1), axis=2)
    s = edges.sum(axis=1) / 2
    heron = np.sqrt(s * np.prod(s[:, None] - edges, axis=1))
    areas = mesh.area_faces * 1e6
    np.testing.assert_allclose(heron, areas, rtol=1e-7, atol=1e-10)
    np.testing.assert_array_equal(heron < 1, areas < 1)
    small = areas < 1
    return dict(faces=len(areas), zero=int((areas == 0).sum()),
                minimum_mm2=float(areas.min()), below_one=int(small.sum()),
                largest_below_mm2=float(areas[small].max()),
                smallest_above_mm2=float(areas[~small].min()),
                below_one_at_double_scale=int((areas * 4 < 1).sum()))


if __name__ == '__main__':
    print(audit())
