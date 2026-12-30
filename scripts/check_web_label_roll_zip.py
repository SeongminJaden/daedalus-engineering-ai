"""Check the static pose and directional artwork in one archived WEB OBJ."""
import io
from pathlib import Path
import sys
from zipfile import ZipFile

import numpy as np
from PIL import Image
from scipy.spatial import cKDTree

from scripts.audit_obj_texture_indices import audit
from scripts.check_label_roll_obj_texture import object_arrays
from scripts.prepare_label_roll_texture_motion import SOURCE_SHA, SPOOL, sha
from scripts.review_label_roll_texture_motion import binding, sample
from scripts.screen_label_roll_texture_visibility import (
    BACKGROUND, CAMERAS, CENTER, first_hit, offsets, probe_coordinates, project, scene_parts,
)

ARCHIVE = '6a02e03ca594523fbc3643fb42e5ba1655e76d1b1f89071e7efdd726b84a6ef9'


def front_faces(triangles, eye):
    """Use OBJ winding rather than interpolated shading normals."""
    a, b, c = triangles.transpose(1, 0, 2)
    normals = np.cross(b - a, c - a)
    return np.einsum('ij,ij->i', normals, eye - a) > 0


def check(source, delivery):
    if sha(source) != SOURCE_SHA or sha(delivery) != ARCHIVE:
        raise ValueError('Expected the registered source and OBJ delivery')
    base = 'label-roll-texture-motion'
    with ZipFile(io.BytesIO(delivery)) as archive:
        obj = archive.read(base+'.obj').decode()
        mtl = archive.read(base+'.mtl').decode()
        material = mtl.split('newmtl synthetic-spool-direction\n')[1].split('newmtl ')[0]
        png = material.split('map_Kd ')[1].splitlines()[0]
        image = np.array(Image.open(io.BytesIO(archive.read(png))).convert('RGB'))
    report = audit(obj)
    if any(row['invalid_corners'] for row in report['textured_objects']):
        raise ValueError('Out-of-range texture reference')
    print(report)
    positions, uv, faces, _, _ = object_arrays(obj, SPOOL)
    ref, ref_uv, pixels = binding(source)
    np.testing.assert_array_equal(image, pixels)
    corners = uv[faces[:, :, 1]].copy()
    corners[:, :, 1] = 1 - corners[:, :, 1]
    np.testing.assert_allclose(corners, ref_uv, atol=1e-6, rtol=0)
    np.testing.assert_allclose(positions[faces[:, :, 0]], ref, atol=1e-6, rtol=0)
    meshes, base_max = scene_parts(source)
    shifts = offsets(source, 1.)
    parts, start = {}, 0
    for block in ('\n'+obj).split('\no ')[1:]:
        lines = block.splitlines()
        name = lines[0].strip()
        vertices = np.array([line.split()[1:4] for line in lines if line.startswith('v ')], float)
        if name in meshes:
            if name == SPOOL and 'usemtl synthetic-spool-direction' not in lines:
                raise ValueError('Missing spool material')
            f = np.array([[int(k.split('/')[0])-1-start for k in line.split()[1:]]
                          for line in lines if line.startswith('f ')])
            if f.min() < 0 or f.max() >= len(vertices):
                raise ValueError('Nonlocal fixture indices')
            triangles = vertices[f]
            expected = meshes[name].triangles + shifts.get(name, 0.)
            np.testing.assert_allclose(triangles, expected, atol=1e-6, rtol=0)
            parts[name] = triangles
        else:
            base_max = max(base_max, vertices[:, 0].max())
        start += len(vertices)
    if len(parts) != len(meshes):
        raise ValueError('Incomplete fixture')
    points, coords, _ = probe_coordinates(source)
    distance, ids = cKDTree(ref.mean(axis=1)).query(points)
    if distance.max() > 1e-7:
        raise ValueError('Unregistered probe')
    colors = sample(corners[ids].mean(axis=1), image)
    np.testing.assert_array_equal(colors, sample(coords, pixels))
    cues = np.any(colors != BACKGROUND, axis=1)
    fixture = np.concatenate(list(parts.values()))
    for name, eye in CAMERAS.items():
        if min(eye[0], points[:, 0].min()) <= base_max:
            raise ValueError('Possible occlusion by base')
        xy, _ = project(points, eye, CENTER+[0, .865, 0], [0, 0, -1])
        front = fixture[front_faces(fixture, eye)]
        visible, front_visible = [], []
        for i, (ray, (x, y)) in enumerate(zip(points-eye, xy, strict=True)):
            depth = np.linalg.norm(ray)
            hit = first_hit(fixture, eye, ray/depth)
            if not np.isfinite(hit) or hit > depth+1e-6:
                raise ValueError('Unresolved ray')
            if hit >= depth-1e-6 and 0 <= x < 1280 and 0 <= y < 720:
                visible.append(i)
            near = first_hit(front, eye, ray/depth)
            if abs(near-depth) <= 1e-6 and 0 <= x < 1280 and 0 <= y < 720:
                front_visible.append(i)
        if visible != front_visible:
            raise ValueError(f'{name}: two-sided {visible}, front-only {front_visible}')
        print(name, visible, 'cues', [i for i in visible if cues[i]])


if __name__ == '__main__':
    check(Path(sys.argv[1]).read_bytes(), Path(sys.argv[2]).read_bytes())
