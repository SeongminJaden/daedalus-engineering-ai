"""Synthetic wafer transfer. Verify blade gaps at two vertical probes in world space."""
import hashlib
from pathlib import Path

import numpy as np
import trimesh


def build():
    scene = trimesh.Scene()
    for key, sag in [('flat', 0.), ('bowed', .25)]:
        r = np.linspace(0, 150, 25)
        mid = -sag * (1 - (r / 150)**2)
        section = np.vstack((np.column_stack((r, mid - .3875)),
                             np.column_stack((r, mid + .3875))[::-1]))
        mesh = trimesh.creation.revolve(section / 1000, sections=256)
        mesh.apply_transform(trimesh.transformations.rotation_matrix(-np.pi/2, [1, 0, 0]))
        mesh.visual = trimesh.visual.TextureVisuals(material=trimesh.visual.material.PBRMaterial(
            baseColorFactor=[64, 77, 105, 255], metallicFactor=.65, roughnessFactor=.17))
        scene.geometry[key] = mesh
    for i in range(25):
        scene.graph.update(frame_to=f'wafer-{i:02}', translation=[0, i*.01, 0],
                           geometry='bowed' if i == 12 else 'flat')
    return scene.export(file_type='glb')


def gaps(triangles_mm, x, z, offset=0.):
    """Lower and upper margins in mm for an 8.8 mm blade at nominal pitch centers."""
    t = triangles_mm
    near = (t[:, :, 0].min(1) <= x) & (t[:, :, 0].max(1) >= x)
    t = t[near]
    t = t[(t[:, :, 2].min(1) <= z) & (t[:, :, 2].max(1) >= z)]
    basis = np.stack((t[:, :, 0], t[:, :, 2], np.ones(t.shape[:2])), axis=1)
    valid = np.abs(np.linalg.det(basis)) > 1e-10
    rhs = np.broadcast_to(np.array([x, z, 1.])[:, None], (valid.sum(), 3, 1))
    weights = np.linalg.solve(basis[valid], rhs)[:, :, 0]
    heights = (weights * t[valid, :, 1]).sum(1)
    hits = np.sort(heights[weights.min(1) >= -1e-9])
    if len(hits) != 50 or not np.isfinite(hits).all() or np.any(np.diff(hits) < .5):
        raise ValueError('Expected 25 distinct wafer sections')
    centers = np.arange(24)*10 + 5 + offset
    return np.column_stack((centers - 4.4 - hits[1:-1:2], hits[2::2] - centers - 4.4))


if __name__ == '__main__':
    path = Path('artifacts/beta/wafer-stack-001/wafer-stack-001.glb')
    raw = build()
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        path.write_bytes(raw)
    if path.read_bytes() != raw:
        raise SystemExit('Existing source differs')
    print(len(raw), hashlib.sha256(raw).hexdigest())
    mesh = trimesh.load_scene(path, process=False).to_mesh()
    print(len(mesh.faces))
    for x in (1.1, 135.):
        margins = gaps(mesh.triangles * 1000, x, .6)
        print(x, margins[11:13], np.argwhere(margins <= 0))
