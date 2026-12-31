"""Compare identical inspection slots at three rail survey stations."""
from decimal import Decimal
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import sys
from zipfile import ZipFile

import numpy as np
import trimesh

ORIGINS = (0, 64, 4097)


def build():
    scene = trimesh.Scene()
    for origin in ORIGINS:
        for sign, side in ((-1, 'left'), (1, 'right')):
            name = f'rail{origin}_{side}'
            block = trimesh.creation.box(extents=[.010, .040, .060])
            block.apply_translation([sign * .015, 0, 0])
            scene.add_geometry(block, node_name=name, geom_name=name,
                               transform=trimesh.transformations.translation_matrix([origin, 0, 0]))
    return scene.export(file_type='glb')


def gaps(xs):
    for origin in ORIGINS:
        left = max(xs[f'rail{origin}_left'])
        right = min(xs[f'rail{origin}_right'])
        yield (right - left) * 1000


def check(raw):
    scene = trimesh.load_scene(BytesIO(raw), file_type='glb', process=False)
    xs = {}
    for node in scene.graph.nodes_geometry:
        transform, key = scene.graph[node]
        xs[node] = trimesh.transform_points(scene.geometry[key].vertices, transform)[:, 0]
    np.testing.assert_allclose(list(gaps(xs)), 20, rtol=0, atol=1e-5)
    print('Source mm:', list(gaps(xs)))


def inspect(path):
    with ZipFile(path) as archive:
        lines = archive.read('survey-slots-001.obj').decode().splitlines()
    xs = {}
    positions = []
    for line in lines:
        if line.startswith('o '):
            name = line[2:]
            xs[name] = []
        elif line.startswith('v '):
            positions.append(Decimal(line.split()[1]))
        elif line.startswith('f '):
            for corner in line.split()[1:]:
                index = int(corner.split('/')[0])
                if not 1 <= index <= len(positions):
                    raise ValueError('Expected positive OBJ position indices')
                xs[name].append(positions[index - 1])
    if len(xs) != 6 or any(len(x) != 36 for x in xs.values()):
        raise ValueError('Expected six triangulated blocks')
    local = {f'rail{o}_{side}': np.array([x - o for x in xs[f'rail{o}_{side}']], dtype=np.float32)
             for o in ORIGINS for side in ('left', 'right')}
    print('OBJ rebased float32 mm:', list(gaps(local)))
    print('OBJ decimal mm:', list(gaps(xs)))
    print('OBJ world float32 mm:', list(gaps({k: np.asarray(v, dtype=np.float32) for k, v in xs.items()})))


if __name__ == '__main__':
    path = Path('artifacts/beta/survey-slots-001/survey-slots-001.glb')
    raw = build()
    check(raw)
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        path.write_bytes(raw)
    if raw != path.read_bytes():
        raise ValueError('Source changed')
    print(len(raw), sha256(raw).hexdigest())
    if len(sys.argv) == 2:
        inspect(Path(sys.argv[1]))
