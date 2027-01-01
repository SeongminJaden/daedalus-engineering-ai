"""Measure registered bore and cable sections without relying on exported part names."""
import argparse
import io
import json
from pathlib import Path
from zipfile import ZipFile

import numpy as np
import trimesh

from scripts.compare_workcell_bore_returns import REFERENCE, REFERENCE_SHA, SOURCE_NAME, digest
from scripts.measure_workcell_bores import radius_mm


def _crosses_probe_window(points, center):
    # radius_mm skips profiles extending outside its 32 mm local window.
    # A long segment can still cross the pin with both endpoints outside.
    delta = points - center
    if np.max(np.abs(delta)) <= .032:
        return False
    lo = np.minimum(delta[:-1], delta[1:])
    hi = np.maximum(delta[:-1], delta[1:])
    if np.any(((lo <= .009980) & (hi >= -.009980)).all(axis=1)):
        return True
    # A closed plate can surround the entire window without crossing it.
    # Count positive-X ray hits, using half-open edges at shared vertices.
    if not np.array_equal(points[0], points[-1]):
        return False
    a, b = delta[:-1], delta[1:]
    crosses = (a[:, 1] > 0) != (b[:, 1] > 0)
    a, b = a[crosses], b[crosses]
    x = a[:, 0] - a[:, 1] * (b[:, 0] - a[:, 0]) / (b[:, 1] - a[:, 1])
    return np.count_nonzero(x > 0) % 2 == 1


def section(mesh, centers):
    cut = mesh.section(plane_origin=[0, .766, 0], plane_normal=[0, 1, 0])
    loops = [] if cut is None else [cut.vertices[e.points][:, [0, 2]] for e in cut.entities]
    result = []
    for center in centers:
        if any(_crosses_probe_window(points, center) for points in loops):
            result.append(None)
            continue
        radius = radius_mm(loops, center)
        result.append(None if radius is None else (radius - 9.980) * 1000)
    return result


def cable_gaps(mesh):
    """Projected Z gaps at X = 575 mm, or None for ambiguous contours."""
    cut = mesh.section(plane_origin=[.575, 0, 0], plane_normal=[1, 0, 0])
    if cut is None:
        return None
    intervals = []
    for entity in cut.entities:
        yz = cut.vertices[entity.points, 1:] * 1000
        lo, hi = yz.min(axis=0), yz.max(axis=0)
        if np.array_equal(lo, hi):  # A point at a section vertex contributes no span.
            continue
        if (hi < [758, 31]).any() or (lo > [776, 112]).any():
            continue
        if not entity.closed or (lo <= [758, 31]).any() or (hi >= [776, 112]).any():
            return None
        intervals.append((lo[1], hi[1]))
    if len(intervals) != 8:
        return None
    spans = np.array(sorted(intervals))
    return (spans[1:, 0] - spans[:-1, 1]).tolist()


def check(path):
    raw = REFERENCE.read_bytes()
    if digest(raw) != REFERENCE_SHA:
        raise ValueError('Changed bore reference')
    ref, = [r for r in json.loads(raw)['cases'] if r['file'] == SOURCE_NAME]
    centers = np.array([row['center_xz_m'] for row in ref['bushings']])
    blob = path.read_bytes()
    if path.suffix.lower() == '.zip':
        with ZipFile(io.BytesIO(blob)) as archive:
            obj, = [n for n in archive.namelist() if n.lower().endswith('.obj')]
            scene = trimesh.load_scene(io.BytesIO(archive.read(obj)), file_type='obj',
                                       process=False, skip_materials=True)
    elif path.suffix.lower() == '.stl':
        # Greneta WEB STL uses millimetres and maps (X, Y, Z) to (X, -Z, Y).
        scene = trimesh.load_scene(io.BytesIO(blob), file_type='stl', process=False)
        scene.apply_transform(np.array([[.001, 0, 0, 0], [0, 0, .001, 0],
                                        [0, -.001, 0, 0], [0, 0, 0, 1]]))
    else:
        scene = trimesh.load_scene(io.BytesIO(blob), file_type='glb', process=False)
    # A different job or unit system can otherwise look like 36 missing bores.
    expected = np.array([[-.080, 0, -.840], [1.240, .826, .120]])
    if scene.bounds is None or not np.allclose(scene.bounds, expected, atol=.001, rtol=0):
        raise ValueError(f'Check workcell identity, units and registration: {scene.bounds}')
    mesh = scene.to_mesh()
    return dict(sha256=digest(blob), source_axes=[r['name'] for r in ref['bushings']],
                nominal_clearance_um=section(mesh, centers.round(3)),
                bounds_clearance_um=section(mesh, centers),
                midpoint_z_gaps_mm=cable_gaps(mesh))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('candidate', type=Path, help='Registered GLB or OBJ ZIP in metres, or Greneta WEB STL in mm')
    print(json.dumps(check(parser.parse_args().candidate), allow_nan=False, indent=2))
