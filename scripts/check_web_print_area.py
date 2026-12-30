"""Audit WEB print metrics against source areas and signed tetrahedron sums."""
from hashlib import sha256
import io

import numpy as np
import trimesh

from scripts.workcell_separation import build


def signed_sum(triangles):
    a, b, c = triangles.transpose(1, 0, 2)
    return float(np.einsum('ij,ij->', a, np.cross(b-a, c-a)) / 6)


def volume_control(scene):
    parts = scene.dump()
    marker, = [m for m in parts if m.metadata.get('name') == 'tag17']
    if marker.is_watertight or len(marker.faces) != 2:
        raise ValueError('Expected an open two-face marker')
    closed = [m for m in parts if m is not marker]
    if len(closed) != 146 or not all(m.is_volume for m in closed):
        raise ValueError('Unexpected closed-shell control')
    shift = np.array([0., 1., 0.])
    shells = np.concatenate([m.triangles for m in closed])
    triangles = scene.to_mesh().triangles
    np.testing.assert_allclose(signed_sum(shells), signed_sum(shells + shift), atol=1e-12, rtol=0)
    delta = signed_sum(triangles + shift) - signed_sum(triangles)
    np.testing.assert_allclose(delta, marker.area / 3, atol=1e-12, rtol=0)
    return dict(all_m3=signed_sum(triangles), closed_sum_m3=signed_sum(shells),
                marker_m3=signed_sum(marker.triangles), translated_m3=signed_sum(triangles + shift))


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
    return dict(signed_sums=volume_control(scene), faces=len(areas), zero=int((areas == 0).sum()),
                minimum_mm2=float(areas.min()), below_one=int(small.sum()),
                largest_below_mm2=float(areas[small].max()),
                smallest_above_mm2=float(areas[~small].min()),
                below_one_at_double_scale=int((areas * 4 < 1).sum()))


if __name__ == '__main__':
    print(audit())
