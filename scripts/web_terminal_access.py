"""Static tool access through insulated battery terminal eyelets, dimensions in mm."""
import hashlib
import io
from pathlib import Path
from zipfile import ZipFile

import numpy as np
import trimesh


def build():
    scene = trimesh.Scene()
    for x in (-15, 15):
        for name, outer, inner, z, color, metal in [
            ('insulator', 9, 3.5, -1, [55, 60, 68], 0.),
            ('lug', 7, 3.25, 1, [184, 111, 65], .9),
        ]:
            mesh = trimesh.creation.annulus(r_min=inner, r_max=outer, height=2, sections=128)
            mesh.apply_scale(.001)
            mesh.visual = trimesh.visual.TextureVisuals(material=trimesh.visual.material.PBRMaterial(
                baseColorFactor=color + [255], metallicFactor=metal, roughnessFactor=.4))
            dx = -.35 if name == 'lug' and x > 0 else 0.
            pose = trimesh.transformations.translation_matrix([(x+dx)/1000, 0, z/1000])
            scene.add_geometry(mesh, node_name=f'{name}{x}', transform=pose)
    return scene.export(file_type='glb')


def load_mesh(blob):
    if blob.startswith(b'PK'):
        with ZipFile(io.BytesIO(blob)) as archive:
            obj, = [n for n in archive.namelist() if n.endswith('.obj')]
            scene = trimesh.load_scene(io.BytesIO(archive.read(obj)), file_type='obj',
                                       skip_materials=True, process=False)
    else:
        scene = trimesh.load_scene(io.BytesIO(blob), file_type='glb', process=False)
    return scene.to_mesh()


def shared_window(blob):
    """Feasible lateral shift of two fixed-pitch probes in this extruded fixture."""
    mesh = load_mesh(blob)
    points = mesh.vertices * 1000
    lower, upper = -np.inf, np.inf
    for x in (-15, 15):
        local = points[:, :2] - [x, 0]
        near = np.linalg.norm(local, axis=1) < 4
        middle = set(map(tuple, local[near & np.isclose(points[:, 2], 0, atol=1e-6)]))
        for z in (-2, 2):
            end = near & np.isclose(points[:, 2], z)
            ring = np.unique(local[end], axis=0)
            if len(ring) != 128 or not middle.issuperset(map(tuple, ring)):
                raise ValueError('Expected a complete 128-sided bore')
            ring = ring[np.argsort(np.arctan2(ring[:, 1], ring[:, 0]))]
            edges = np.roll(ring, -1, axis=0) - ring
            outward = edges[:, [1, 0]] * [1, -1]
            outward /= np.linalg.norm(outward, axis=1)[:, None]
            room = (outward * ring).sum(axis=1) - 3
            nx = outward[:, 0]
            if np.any((nx == 0) & (room < 0)):
                raise ValueError('No lateral solution')
            lower = max(lower, (room[nx < 0] / nx[nx < 0]).max())
            upper = min(upper, (room[nx > 0] / nx[nx > 0]).min())
    if lower > upper:
        raise ValueError('No lateral solution')
    return float(lower), float(upper)


def margins(blob, shift_mm=0.):
    mesh = load_mesh(blob)
    rows = []
    for z in (-1, 1):
        cut = mesh.section(plane_normal=[0, 0, 1], plane_origin=[0, 0, z/1000])
        if cut is None or len(cut.entities) != 4 or not all(e.closed for e in cut.entities):
            raise ValueError('Expected four closed contours')
        for x in (-15, 15):
            loops = [cut.vertices[e.points, :2]*1000 - [x + shift_mm, 0] for e in cut.entities]
            local = [line for line in loops if np.max(np.abs(line)) < 11]
            if len(local) != 2:
                raise ValueError('Expected bore and outer boundary')
            distances = []
            for line in local:
                angles = np.unwrap(np.arctan2(line[:, 1], line[:, 0]))
                if abs(angles[-1] - angles[0]) < np.pi:
                    raise ValueError('Probe axis outside contour')
                a, v = line[:-1], np.diff(line, axis=0)
                t = np.clip(-(a*v).sum(1)/(v*v).sum(1), 0, 1)
                distances.append(np.linalg.norm(a + t[:, None]*v, axis=1).min())
            rows.append(float(min(distances) - 3))
    return rows


if __name__ == '__main__':
    blob = build()
    path = Path('artifacts/beta/terminal-access-001/terminal-access-001.glb')
    path.parent.mkdir(exist_ok=True, parents=True)
    if not path.exists():
        path.write_bytes(blob)
    assert path.read_bytes() == blob
    print(hashlib.sha256(blob).hexdigest(), len(blob), margins(blob))
