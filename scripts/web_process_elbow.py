"""Original synthetic hollow process elbow. Coordinates and dimensions are in metres."""
import argparse
from pathlib import Path

import numpy as np
import trimesh

BORE_RADIUS_M = .020
BEND_RADIUS_M = .075
STRAIGHT_M = .012
FLANGE_M = .008
OUTER_M = .024
FLANGE_RADIUS_M = .044
BOLT_CIRCLE_RADIUS_M = .034
BOLT_HOLE_RADIUS_M = .0035
ARC_M = np.pi * BEND_RADIUS_M / 2
LENGTH_M = 2 * STRAIGHT_M + ARC_M
ANGLES = np.arange(96) * (2 * np.pi / 96)


def _frame(s):
    theta = np.clip((s - STRAIGHT_M) / BEND_RADIUS_M, 0, np.pi / 2)
    center = np.array([BEND_RADIUS_M * np.sin(theta) + min(s - STRAIGHT_M, 0),
                       BEND_RADIUS_M * (1 - np.cos(theta)) + max(s - STRAIGHT_M - ARC_M, 0),
                       0.])
    tangent = np.array([np.cos(theta), np.sin(theta), 0.])
    radial = np.array([-np.sin(theta), np.cos(theta), 0.])
    return center, tangent, radial


def path(t):
    """Centerline at normalized distance t from inlet to outlet, including flanges."""
    if not np.isfinite(t) or not 0 <= t <= 1:
        raise ValueError("t must be a finite fraction between 0 and 1")
    return _frame(t * LENGTH_M)[0]


def _mesh(vertices, faces):
    mesh = trimesh.Trimesh(vertices=vertices, faces=faces, process=True)
    mesh.fix_normals()
    return mesh


def _strip(faces, a, b):
    for j in range(len(a)):
        k = (j + 1) % len(a)
        faces.extend(((a[j], a[k], b[k]), (a[j], b[k], b[j])))


def _shell(profile):
    vertices, faces, rings = [], [], []
    for s, radius in profile:
        center, _, radial = _frame(s)
        rings.append(np.arange(len(vertices), len(vertices) + len(ANGLES)))
        vertices.extend(center + radius * (np.cos(ANGLES)[:, None] * radial
                        + np.sin(ANGLES)[:, None] * [0, 0, 1]))
    for a, b in zip(rings, rings[1:] + rings[:1]):
        _strip(faces, a, b)
    return _mesh(vertices, faces)


def _flange():
    # Each of eight annular sectors has one open bolt hole. Connect its clipped
    # polar perimeter to the hole along rays from the bolt centre.
    vertices, faces = [], []
    for i in range(8):
        theta = i * np.pi / 4
        a = np.linspace(theta - np.pi / 8, theta + np.pi / 8, 13)
        radius = np.linspace(BORE_RADIUS_M, FLANGE_RADIUS_M, 9)
        contour = [(r, a[0]) for r in radius[:-1]]
        contour += [(FLANGE_RADIUS_M, angle) for angle in a[:-1]]
        contour += [(r, a[-1]) for r in radius[:0:-1]]
        contour += [(BORE_RADIUS_M, angle) for angle in a[:0:-1]]
        outer = np.array([[r*np.cos(angle), r*np.sin(angle)] for r, angle in contour])
        center = BOLT_CIRCLE_RADIUS_M * np.array([np.cos(theta), np.sin(theta)])
        rays = outer - center
        hole = center + BOLT_HOLE_RADIUS_M * rays / np.linalg.norm(rays, axis=1)[:, None]
        rings = []
        for x, yz in [(0, outer), (0, hole), (FLANGE_M, hole), (FLANGE_M, outer)]:
            rings.append(np.arange(len(vertices), len(vertices) + len(yz)))
            vertices.extend(np.column_stack((np.full(len(yz), x), yz)))
        for left, right in zip(rings[:3], rings[1:]):
            _strip(faces, left, right)
        # Only the inner and outer cylindrical lands are exposed. Adjacent
        # sectors join at their radial edges after vertices are welded.
        for j in list(range(8, 20)) + list(range(28, 40)):
            k = (j + 1) % len(outer)
            f, b = rings[0], rings[3]
            faces.extend(((b[j], b[k], f[k]), (b[j], f[k], f[j])))
    return _mesh(vertices, faces)


def build():
    """Return a self-contained binary glTF for the elbow and its two flanges."""
    scene = trimesh.Scene()

    def add(name, mesh, rgb, metallic, roughness):
        material = trimesh.visual.material.PBRMaterial(
            name=name, baseColorFactor=[*rgb, 255], metallicFactor=metallic,
            roughnessFactor=roughness)
        mesh.visual = trimesh.visual.TextureVisuals(material=material)
        scene.add_geometry(mesh, geom_name=name, node_name=name)

    stations = np.r_[FLANGE_M, np.linspace(STRAIGHT_M, STRAIGHT_M + ARC_M, 65),
                     LENGTH_M - FLANGE_M]
    add("Blue enamel pipe", _shell([(s, OUTER_M) for s in stations] +
        [(s, BORE_RADIUS_M) for s in reversed(stations)]), [31, 91, 119], .3, .38)
    flange = _flange()
    add("Machined steel inlet", flange.copy().apply_translation(path(0)),
        [177, 183, 185], .86, .30)
    transform = trimesh.transformations.rotation_matrix(np.pi / 2, [0, 0, 1])
    transform[:3, 3] = _frame(LENGTH_M - FLANGE_M)[0]
    add("Machined steel outlet", flange.apply_transform(transform), [177, 183, 185], .86, .30)
    for label, start in [("Inlet", FLANGE_M), ("Outlet", LENGTH_M - FLANGE_M - .0024)]:
        profile = [(start, OUTER_M), (start + .0007, OUTER_M + .001),
                   (start + .0013, OUTER_M + .0012), (start + .0024, OUTER_M)]
        add(label + " weld bead", _shell(profile), [108, 111, 101], .74, .52)
    return scene.export(file_type="glb")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.write_bytes(build())
