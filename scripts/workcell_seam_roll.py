"""Rotate the equal-cost orthographic ray grid about its viewing axis."""
import json

import numpy as np
import trimesh

from scripts.measure_roller_visibility import first_hits
from scripts.workcell_seam_interlace import LAYOUTS as BASE_LAYOUTS, PHASES, PITCH, SIZE, camera_fixture, changed

# A four-point Latin hypercube occupies each horizontal and vertical phase once.
LAYOUTS = {**BASE_LAYOUTS, "stratified": [(x, PHASES[i]) for x, i in zip(PHASES, (1, 3, 0, 2))]}
ANGLES = (0, 45, 90, 135)
SHIFTS = tuple(float(x) for x in np.arange(-3.5, 4., 1.))


def rays(offsets, degrees):
    x, z = np.meshgrid(np.arange(SIZE[0]) + .5 - SIZE[0]/2, SIZE[1]/2 - np.arange(SIZE[1]) - .5)
    points = np.concatenate([np.column_stack((x.ravel()+dx, z.ravel()+dz)) for dx, dz in offsets])
    theta = np.deg2rad(degrees)
    c, s = np.cos(theta), np.sin(theta)
    return PITCH * points @ np.array([[c, s], [-s, c]])


def evaluate(meshes, faces, center, angles, *, scan_xz=(1., 0.)):
    direction = np.asarray(scan_xz, dtype=float)
    if direction.shape != (2,) or not np.isclose(np.linalg.norm(direction), 1., rtol=0., atol=1e-12):
        raise ValueError("Expected unit XZ scan direction")
    groups = [(angle, layout, shift) for angle in angles for layout in LAYOUTS for shift in SHIFTS]
    coordinates = np.stack([rays(LAYOUTS[name], angle) + direction*(shift*1e-6) for angle, name, shift in groups])
    images = project(meshes, faces, center, coordinates)
    counts = changed(*images).sum(axis=1)
    rows = []
    for angle in angles:
        for name in LAYOUTS:
            hits = [int(n) for (a, layout, _), n in zip(groups, counts) if a == angle and layout == name]
            rows.append(dict(roll_deg=angle, layout=name, hits=hits, detections=sum(n > 0 for n in hits)))
    return rows


def project(meshes, faces, center, coordinates):
    # Hold the physical scan direction fixed while rotating the camera grid.
    images = []
    for mesh in meshes:
        vertices = mesh.vertices - center
        projected = vertices[faces][:, :, [0, 2]]
        lo = coordinates.min(axis=(0, 1))
        hi = coordinates.max(axis=(0, 1))
        keep = np.all((projected.min(axis=1) <= hi) & (projected.max(axis=1) >= lo), axis=1)
        crop = trimesh.Trimesh(vertices, faces[keep], process=False)
        images.append(first_hits([("fixture", crop)], 1, -1, coordinates[:, :, 0], coordinates[:, :, 1])[0])
    return images


def study():
    base, pair, faces, center = camera_fixture()
    rows = evaluate([m for _, m, _ in pair], faces, center, ANGLES)
    return dict(schema="daedalus.seam_roll.v1", source_sha256=base["source_sha256"],
                offsets_pixels={k: [list(p) for p in v] for k, v in LAYOUTS.items()},
                rays_per_image=len(rays(LAYOUTS["square"], 0)), center_shifts_um=list(SHIFTS), results=rows)


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, sort_keys=True, allow_nan=False))
