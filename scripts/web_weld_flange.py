"""Synthetic automotive flange with two pierced datums and six spot-weld impressions."""
import hashlib
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.spatial import Delaunay
import trimesh


def finish():
    row, col = np.indices((512, 1024))
    x, y = (col + .5) / 4 - 128, 64 - (row + .5) / 4
    rng = np.random.default_rng(171)
    grain = rng.normal(0, 2, x.shape) + rng.normal(0, 1, (512, 1))
    color = np.array([68, 94, 102]) + grain[:, :, None]
    height = np.zeros_like(x)
    for cx in range(-100, 101, 40):
        r = np.hypot(x - cx, y - 40)
        height -= .45 * np.exp(-(r / 2.3)**2)
        color += np.exp(-((r - 3.5) / .8)**2)[:, :, None] * [22, 9, -5]
    # Tangent +X and bitangent -Y follow increasing glTF U and V on the top.
    dv, du = np.gradient(height, .25)
    normal = np.stack((-du, -dv, np.ones_like(x)), axis=-1)
    normal /= np.linalg.norm(normal, axis=-1, keepdims=True)
    return trimesh.visual.material.PBRMaterial(
        name="Painted flange", metallicFactor=.15, roughnessFactor=.42,
        baseColorTexture=Image.fromarray(np.rint(color).astype('uint8')),
        normalTexture=Image.fromarray(np.rint(127.5 * (1 + normal)).astype('uint8')))


def build(*, compact_back=False):
    """Keep the archived WEB input by default. Compact for a clean control."""
    # Dimensions in mm. Both faces follow the same raised rib profile.
    theta = np.arange(96) * np.pi / 48
    circle = 6 * np.column_stack((np.cos(theta), np.sin(theta)))
    ys = np.r_[-64, np.arange(-24, -7), 64]
    points = np.vstack([np.column_stack((np.full(len(ys), x), ys)) for x in range(-128, 129, 8)]
                       + [circle + [x, 14] for x in (-88, 88)])
    faces = Delaunay(points).simplices
    for x in (-88, 88):
        centers = points[faces].mean(axis=1)
        faces = faces[np.linalg.norm(centers - [x, 14], axis=1) > 6]
    z = 2 * (1 + np.cos(np.pi * np.clip((points[:, 1]+16)/8, -1, 1)))
    top = trimesh.Trimesh(np.column_stack((points, z)) / 1000, faces, process=False)
    top.visual = trimesh.visual.TextureVisuals(uv=points / [256, 128] + .5, material=finish())
    edges = top.edges[trimesh.grouping.group_rows(top.edges_sorted, require_count=1).ravel()]
    a, b = edges.T
    n = len(points)
    shell = trimesh.Trimesh(np.vstack((top.vertices, top.vertices - [0, 0, .0015])),
                            np.vstack((faces[:, ::-1]+n, np.c_[b, a, a+n], np.c_[b, a+n, b+n])), process=False)
    if compact_back:
        shell.remove_unreferenced_vertices()
    shell.visual = trimesh.visual.TextureVisuals(material=trimesh.visual.material.PBRMaterial(
        name="Bare edges and back", baseColorFactor=[125, 130, 132, 255],
        metallicFactor=.85, roughnessFactor=.48))
    scene = trimesh.Scene()
    for name, mesh in [('paint', top), ('back', shell)]:
        scene.add_geometry(mesh, geom_name=name, node_name=name)
    return scene.export(file_type='glb', include_normals=True)


if __name__ == '__main__':
    out = Path('artifacts/beta/weld-flange-001/weld-flange-001.glb')
    out.parent.mkdir(parents=True, exist_ok=True)
    data = build()
    if not out.exists():
        out.write_bytes(data)
    if out.read_bytes() != data:
        raise SystemExit('Artifact differs')
    print(len(data), hashlib.sha256(data).hexdigest())
