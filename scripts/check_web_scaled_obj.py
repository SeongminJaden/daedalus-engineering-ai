"""Replay the 48 radial measurements on the archived scaled workcell."""
from hashlib import sha256
from pathlib import Path
import sys
from zipfile import ZipFile

import numpy as np

from scripts.screen_web_transform_hierarchy import (
    CHILD, NAME, PARENT, SCALE, first_hit, parse, scene,
)


def check(source, archive):
    blob = source.read_bytes()
    if sha256(blob).hexdigest() != 'd8680210d09c893ae8232d57afb6d43f3078da2a09d0c76d255da3eb0872e1f7':
        raise ValueError('Unexpected source')
    if sha256(archive.read_bytes()).hexdigest() != '476f2af364514be98b3aec09275776233ed488cf663effbba0d4806eb0816185':
        raise ValueError('Unexpected OBJ archive')
    p, f = scene.scene_parts(blob)[NAME]
    doc, _ = parse(blob)
    mount, = [n for n in doc['nodes'] if n.get('name') == 'synthetic-scaled-fixture']
    pivot = np.array(mount['translation'])
    with ZipFile(archive) as z:
        obj = '\n' + z.read('web-scaled-fixture-001.obj').decode()
    before, block = obj.split('\no ' + NAME + '\n')
    lines = block.split('\no ', 1)[0].splitlines()
    q = np.array([s.split()[1:4] for s in lines if s.startswith('v ')], float)
    g = np.array([[int(c.split('/')[0]) for c in s.split()[1:]]
                  for s in lines if s.startswith('f ')]) - before.count('\nv ') - 1
    np.testing.assert_array_equal(f, g)
    np.testing.assert_allclose(p, q, rtol=0, atol=1e-6)
    transform = PARENT.as_matrix() @ np.diag(SCALE) @ CHILD.as_matrix()
    errors = []
    for depth in (-.015, 0., .015):
        origin = pivot + transform @ [0., depth, 0.]
        for angle in np.arange(16)*np.pi/8:
            ray = transform @ [np.cos(angle), 0., np.sin(angle)]
            ray /= np.linalg.norm(ray)
            errors.append(abs(first_hit(p[f], origin, ray) - first_hit(q[g], origin, ray)))
    if not np.isfinite(errors).all():
        raise ValueError('Missing radial hit')
    return dict(rays=len(errors), max_radial_um=max(errors)*1e6,
                max_vertex_um=float(np.linalg.norm(p-q, axis=1).max()*1e6))


if __name__ == '__main__':
    print(check(Path(sys.argv[1]), Path(sys.argv[2])))
