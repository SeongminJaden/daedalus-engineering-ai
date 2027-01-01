"""Synthetic cast-style flange. All CAD and section coordinates in mm."""

from io import BytesIO

import numpy as np
import trimesh


def source():
    import build123d as cad

    with cad.BuildPart() as housing:
        cad.Box(124, 98, 12)
        cad.fillet(housing.edges().filter_by(cad.Axis.Z), radius=12)
        with cad.Locations((0, 0, 20)):
            cad.Cylinder(39, 30)
        root = [
            e
            for e in housing.edges()
            if e.geom_type == cad.GeomType.CIRCLE
            and abs(e.radius - 39) < 1e-6
            and abs(e.center().Z - 6) < 1e-6
        ]
        cad.fillet(root, radius=5)
        with cad.Locations(*[(x, y, 0) for x in (-48, 48) for y in (-35, 35)]):
            cad.Cylinder(5.5, 18, mode=cad.Mode.SUBTRACT)
        with cad.Locations((0, 0, 15)):
            cad.Cylinder(26, 46, mode=cad.Mode.SUBTRACT)
        with cad.Locations((0, 0, 27)):
            cad.Cylinder(31.015, 20, mode=cad.Mode.SUBTRACT)
    vertices, faces = housing.part.tessellate(0.001, 0.03)
    mesh = trimesh.Trimesh(np.array([tuple(v) for v in vertices]) / 1000, faces)
    return mesh.export(file_type="glb")


def clearance(mesh):
    """Signed radial gap to a coaxial 62 mm ring on either side of the stop."""
    if not mesh.is_volume or mesh.euler_number != -8:
        raise ValueError("Expected a closed housing with five through holes")
    result = []
    for z in (16.9, 17.1, 34.9):
        edges = trimesh.intersections.mesh_plane(mesh, [0, 0, 1], [0, 0, z / 1000])
        xy = edges[:, :, :2] * 1000
        a, b = xy.transpose(1, 0, 2)
        d = b - a
        keep = np.linalg.norm(d, axis=1) > 1e-9
        a, d = a[keep], d[keep]
        t = np.clip(-(a * d).sum(axis=1) / (d * d).sum(axis=1), 0, 1)
        # A long facet can cross the gauge with both ends outside the bore.
        radius = np.linalg.norm(a + t[:, None] * d, axis=1).min(initial=np.inf)
        if not radius < 34:
            raise ValueError("Missing bore")
        result.append((radius - 31) * 1000)
    return np.array(result)


def read_glb(blob):
    return trimesh.load_scene(BytesIO(blob), file_type="glb", process=False).to_mesh()
