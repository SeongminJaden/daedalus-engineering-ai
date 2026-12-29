"""Check bore and paint registration on opposed instances of one inspection coupon."""
import hashlib
import io
from pathlib import Path

import numpy as np
import trimesh

from scripts.web_worn_plate import build as coupon

CELL = Path('docs/physical_ai/complex-workcell-002.glb')
CELL_SHA = 'e6d08990e13db08b46be728a7e1a78532b8223049aeb573d0eb4898b8b3ff032'
PLATE_SHA = '194d9461e2ee0e12308ceecb92057e8b6935f0d64d3d5186fb67c08a8d803b17'
POSES = [('forward', .35, 1), ('reverse', .75, -1)]


def load(raw):
    return trimesh.load_scene(io.BytesIO(raw), file_type='glb', process=False)


def build():
    base, plate = CELL.read_bytes(), coupon()
    if hashlib.sha256(base).hexdigest() != CELL_SHA or hashlib.sha256(plate).hexdigest() != PLATE_SHA:
        raise ValueError('Unregistered workcell or plate')
    scene = load(base)
    scene.geometry['coupon'] = load(plate).geometry['Inspection plate']
    for name, x, sign in POSES:
        pose = np.diag([sign, 1., sign, 1.])
        pose[:3, 3] = [x, .80, -.2]
        scene.graph.update(frame_to=name, matrix=pose, geometry='coupon')
    return scene.export(file_type='glb')


def inspect(scene):
    for name, x, sign in POSES:
        pose, key = scene.graph[name]
        mesh = scene.geometry[key]
        xyz = trimesh.transform_points(mesh.vertices, pose)
        top = np.isclose(xyz[:, 1], .803, rtol=0, atol=1e-7)
        planar = xyz[:, [0, 2]]
        hole = [x - sign*.048, -.2 + sign*.016]
        rim = planar[top & np.isclose(np.linalg.norm(planar-hole, axis=1), .005, atol=1e-7)]
        if len(rim) != 67 or np.max(abs(rim.min(0) + rim.max(0) - 2*np.array(hole))) > 2e-7:
            raise ValueError('Bore mismatch')
        faces = mesh.faces[top[mesh.faces].all(axis=1)]
        vertices = planar[faces]
        basis = np.concatenate([vertices, np.ones((*vertices.shape[:2], 1))], axis=2)
        rgb = np.asarray(mesh.visual.material.baseColorTexture)
        samples = []
        for col in (130, 140, 150):
            point = [x + sign*(col-320)*.0002, -.2 + sign*(68-160)*.0002, 1]
            weights = point @ np.linalg.inv(basis)
            hit = np.flatnonzero(weights.min(axis=1) >= -1e-7)
            if not len(hit):
                raise ValueError('No top surface')
            i = hit[0]
            u, v = weights[i] @ mesh.visual.uv[faces[i]]
            samples.append(int(rgb[int((1-v)*320), int(u*640), 0]))
        if samples != [79, 236, 236]:
            raise ValueError('Notch mismatch')
        yield name, hole, samples


if __name__ == '__main__':
    raw = build()
    print(list(inspect(load(raw))))
    out = Path('artifacts/beta/coupon-sort-001/coupon-sort-001.glb')
    out.parent.mkdir(parents=True, exist_ok=True)
    if not out.exists():
        out.write_bytes(raw)
    if out.read_bytes() != raw:
        raise ValueError('Existing fixture differs')
    print(len(raw), hashlib.sha256(raw).hexdigest())
