"""Depth-resolved ideal gauge test on a registered, separable dowel assembly."""
from hashlib import sha256
from io import BytesIO
import json
from zipfile import ZipFile

import numpy as np
import trimesh

from scripts.dowel_registration import ARCHIVE, fit_axis, PIN_RADIUS
from scripts.measure_workcell_depth import face_clearance
from scripts.measure_bushing_entry_depth import entry_bracket


def parts(scene):
    names = ["dowel-plate", "dowel-0", "dowel-1"]
    if sorted(scene.graph.nodes_geometry) != sorted(names):
        raise ValueError("Expected three named parts")
    solids = []
    for name, euler in zip(names, (-2, 2, 2)):
        transform, key = scene.graph[name]
        mesh = scene.geometry[key].copy().apply_transform(transform)
        mesh.merge_vertices()
        if not mesh.is_volume or mesh.body_count != 1 or mesh.euler_number != euler:
            raise ValueError(f"Changed topology for {name}")
        solids.append(mesh)
    axes = np.array([fit_axis(pin.vertices*1000)[:2] for pin in solids[1:]])/1000
    if not np.allclose(axes, [[0, -.03004], [0, .03004]], rtol=0, atol=1e-8):
        raise ValueError("Register the pin axes to the fixture first")
    return solids[0], axes


def profile(plate, axes):
    # The shared slab kernel takes vertical Y. Here the insertion axis is Z.
    triangles = plate.triangles[:, :, [0, 2, 1]]
    bottom, top = plate.bounds[:, 2]
    if bottom >= -.006 or top <= .006:
        raise ValueError("Insufficient axial span")

    def check(axis, low, high):
        result = face_clearance(triangles, axis, low, high, window=.008)
        return round((result["radius_mm"]-PIN_RADIUS)*1000, 5)

    cuts = np.linspace(bottom, top, 15)
    rows = []
    for axis in axes:
        full = face_clearance(triangles, axis, bottom, top, window=.008)
        margins = [check(axis, a, b) for a, b in zip(cuts, cuts[1:])]
        worst = round((full["radius_mm"]-PIN_RADIUS)*1000, 5)
        if abs(min(margins)-worst) > .0001:
            raise ValueError("Slab union disagrees with full projection")
        # Start 1 mm above the top and report travel relative to that surface.
        bracket = entry_bracket(triangles, axis, PIN_RADIUS, top=top+.001, bottom=bottom, tolerance=1e-7)
        if (worst < 0 and bracket is None) or (worst > 0 and bracket is not None):
            raise ValueError("Gauge descent and full-depth clearance disagree")
        rows.append(dict(full_um=worst, mid_band_um=check(axis, -.00005, .00005),
                         entry_mm=None if bracket is None else [round(d-1, 8) for d in bracket],
                         bands_um=margins, limiting_z_mm=round(full["witness_xyz_m"][1]*1000, 6)))
    return dict(cuts_mm=(cuts*1000).round(7).tolist(), pins=rows)


def ridge(plate):
    """Deliberately constrict only the positive-Y bore at one internal ring."""
    mesh = plate.subdivide().subdivide()
    vertices = mesh.vertices
    center = np.array([0., .030])
    offset = vertices[:, :2]-center
    radius = np.linalg.norm(offset, axis=1)
    ring = (abs(vertices[:, 2]-.0035)<1e-8) & (abs(radius-.00505)<1e-6)
    if not ring.any():
        raise ValueError("Missing internal ring")
    vertices[ring, :2] -= .000020*offset[ring]/radius[ring, None]
    if not mesh.is_volume or mesh.euler_number != -2:
        raise ValueError("Invalid constriction control")
    return mesh


def study():
    with ZipFile(ARCHIVE) as z:
        blob = z.read("dowel-fine.glb")
        digest = sha256(blob).hexdigest()
        ref = next(t for t in json.loads(z.read("measurements.json"))["trials"] if t["name"]=="fine")
        if digest != ref["glb_sha256"]:
            raise ValueError("Unexpected fine input")
    plate, axes = parts(trimesh.load_scene(BytesIO(blob), file_type="glb", process=False))
    return dict(schema="daedalus.dowel_depth.v1", input_sha256=digest,
                fine=profile(plate, axes), synthetic_ridge=profile(ridge(plate), axes))


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, sort_keys=True, allow_nan=False))
