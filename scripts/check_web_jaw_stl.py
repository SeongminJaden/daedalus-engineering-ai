"""Compare binary STL gripper facets with independently baked finger geometry."""
import io
from pathlib import Path
import sys

import numpy as np
import trimesh

from scripts.prepare_mirrored_jaws import build


def reference():
    scene = trimesh.load_scene(io.BytesIO(build('baked')), file_type='glb', process=False)
    return scene.to_mesh().triangles[:, :, [0, 2, 1]] * [1000, -1000, 1000]


def compare(triangles, stored):
    ref = reference()
    if triangles.shape != ref.shape or not np.isfinite(triangles).all():
        raise ValueError('Unexpected jaw geometry')
    if stored.shape != (len(ref), 3) or not np.isfinite(stored).all():
        raise ValueError('Invalid STL facet normals')
    distances = np.linalg.norm(ref.mean(1)[:, None] - triangles.mean(1), axis=2)
    order = distances.argmin(axis=1)
    if len(np.unique(order)) != len(ref):
        raise ValueError('Ambiguous face correspondence')
    actual = triangles[order]
    normal = np.cross(actual[:, 1]-actual[:, 0], actual[:, 2]-actual[:, 0])
    lengths = np.linalg.norm(normal, axis=1)
    if (lengths == 0).any():
        raise ValueError('Degenerate face')
    unit = normal / lengths[:, None]
    normal_errors = np.linalg.norm(stored[order]-unit, axis=1) > 1e-5

    def error(t):
        return np.minimum.reduce([abs(np.roll(t, i, axis=1)-ref).max(axis=(1, 2)) for i in range(3)])

    forward, reverse = error(actual), error(actual[:, ::-1])
    worst = np.minimum(forward, reverse).max()
    if worst > .00001:
        raise ValueError('Geometry differs from the baked control')
    result = {'max_coordinate_error_mm': float(worst)}
    for sign, name in [(-1, 'left'), (1, 'right')]:
        side = (actual[:, :, 0]*sign > 0).all(axis=1)
        pad = side & (abs(actual[:, :, 0]-15*sign) < .00001).all(axis=1)
        result[name] = dict(reversed=int((side & (reverse < forward)).sum()),
                            normal_errors=int(normal_errors[side].sum()),
                            volume_mm3=float(np.linalg.det(actual[side]).sum()/6),
                            inward_pad_mm2=float(lengths[pad & (sign*unit[:, 0] < -.99999)].sum()/2))
    return result


def check(raw):
    if len(raw) != 2084 or int.from_bytes(raw[80:84], 'little') != 40:
        raise ValueError('Expected a 40-facet binary STL')
    facets = np.frombuffer(raw, offset=84, dtype=[('normal', '<f4', 3), ('tri', '<f4', (3, 3)), ('attr', '<u2')])
    return compare(facets['tri'].astype(float), facets['normal'].astype(float))


if __name__ == '__main__':
    print(check(Path(sys.argv[1]).read_bytes()))
