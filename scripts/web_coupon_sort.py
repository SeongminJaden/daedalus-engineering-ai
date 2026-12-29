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


def measure_bores(mesh):
    """Measure a world-space triangle mesh in metres, without node or UV assumptions."""
    section = mesh.section([0, 1, 0], [0, .8015, 0])
    if section is None:
        raise ValueError('Missing coupon section')
    rows = []
    for name, x, sign in POSES:
        loops = []
        for entity in section.entities:
            points = section.vertices[entity.points][:, [0, 2]]
            if np.all(abs(points - [x, -.2]) < [.070, .040]):
                if not entity.closed:
                    raise ValueError('Open coupon section')
                loops.append(np.array([points.min(0), points.max(0)]))
        if len(loops) != 2:
            raise ValueError('Ambiguous coupon section')
        inner, outer = sorted(loops, key=lambda b: np.prod(b[1] - b[0]))
        if not (np.all(inner[0] > outer[0]) and np.all(inner[1] < outer[1])):
            raise ValueError('Non-nested coupon bounds')
        center = inner.mean(axis=0)*1000
        error = np.linalg.norm(center - [x*1000 - sign*48, -200 + sign*16])
        rows.append((name, center.tolist(), float(error)))
    return rows


def gauge_clearances(mesh):
    """Minimum signed radial gap (mm) to a nominal 9.8 mm pin at Y = 800.001 to 803 mm."""
    triangles = mesh.triangles * 1000
    low, high = triangles.min(1), triangles.max(1)
    for name, x, sign in POSES:
        axis = np.array([x*1000 - sign*48, 800., -200 + sign*16])
        keep = ((high >= axis - [6, 0, 6]) & (low <= axis + [6, 3, 6])).all(1)
        vertices = triangles[keep].reshape(-1, 3) - axis
        faces = np.arange(len(vertices)).reshape(-1, 3)
        for normal, y in [([0, 1, 0], .001), ([0, -1, 0], 3)]:
            if not len(faces):
                raise ValueError('Missing bore wall')
            vertices, faces, _ = trimesh.intersections.slice_faces_plane(
                vertices, faces, np.array(normal), np.array([0., y, 0.]))
        if not len(faces):
            raise ValueError('Missing bore wall')

        # The projected origin can fall inside a cap or on a collapsed wall edge.
        a = vertices[faces][:, :, [0, 2]]
        edge = np.roll(a, -1, axis=1) - a
        cross = a[:, :, 0]*edge[:, :, 1] - a[:, :, 1]*edge[:, :, 0]
        inside = (cross > 0).all(1) | (cross < 0).all(1)
        length2 = (edge*edge).sum(2)
        t = np.divide(-(a*edge).sum(2), length2, out=np.zeros_like(length2), where=length2 > 0)
        nearest = a + np.clip(t, 0, 1)[:, :, None]*edge
        radius = 0. if inside.any() else float(np.linalg.norm(nearest, axis=2).min())
        if not np.isfinite(radius) or radius >= 6:
            raise ValueError('Bore outside search window')
        yield name, radius - 4.9


def measure_paint(scene):
    """Sample the red channel at six fixed locations in a textured GLB or OBJ scene."""
    hits = {name: [set() for _ in range(3)] for name, _, _ in POSES}
    for mesh in scene.dump():
        top = np.isclose(mesh.vertices[:, 1], .803, rtol=0, atol=1e-7)
        faces = mesh.faces[top[mesh.faces].all(axis=1)]
        if not len(faces):
            continue
        vertices = mesh.vertices[faces][:, :, [0, 2]]
        basis = np.concatenate([vertices, np.ones((*vertices.shape[:2], 1))], axis=2)
        inverse = np.linalg.inv(basis)
        for name, x, sign in POSES:
            for samples, offset in zip(hits[name], (.038, .036, .034)):
                weights = [x - sign*offset, -.2 - sign*.0184, 1] @ inverse
                for i in np.flatnonzero(weights.min(axis=1) >= -1e-7):
                    visual = mesh.visual
                    material = getattr(visual, 'material', None)
                    image = getattr(material, 'baseColorTexture', None)
                    if image is None:
                        image = getattr(material, 'image', None)
                    if image is None or getattr(visual, 'uv', None) is None:
                        raise ValueError('Missing diffuse texture or UVs')
                    u, v = weights[i] @ visual.uv[faces[i]]
                    if not (0 <= u < 1 and 0 < v <= 1):
                        raise ValueError('Check UV wrapping')
                    if image.mode not in ('RGB', 'RGBA'):
                        image = image.convert('RGB')
                    samples.add(image.getpixel((int(u*image.width), int((1-v)*image.height)))[0])
    if any(len(s) != 1 for row in hits.values() for s in row):
        raise ValueError('Missing or ambiguous paint sample')
    return {name: [next(iter(s)) for s in row] for name, row in hits.items()}


def inspect(scene):
    paint = measure_paint(scene)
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
        samples = paint[name]
        if samples != [79, 236, 236]:
            raise ValueError('Notch mismatch')
        yield name, hole, samples


if __name__ == '__main__':
    raw = build()
    scene = load(raw)
    print(list(inspect(scene)))
    mesh = scene.to_mesh()
    print(measure_bores(mesh))
    print(list(gauge_clearances(mesh)))
    out = Path('artifacts/beta/coupon-sort-001/coupon-sort-001.glb')
    out.parent.mkdir(parents=True, exist_ok=True)
    if not out.exists():
        out.write_bytes(raw)
    if out.read_bytes() != raw:
        raise ValueError('Existing fixture differs')
    print(len(raw), hashlib.sha256(raw).hexdigest())
