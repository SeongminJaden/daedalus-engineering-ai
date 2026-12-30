"""Measure one Y-up section without relying on exported part names."""
import argparse
import io
import json
from pathlib import Path
from zipfile import ZipFile

import numpy as np
import trimesh

from scripts.compare_workcell_bore_returns import REFERENCE, REFERENCE_SHA, SOURCE_NAME, digest
from scripts.measure_workcell_bores import radius_mm


def section(mesh, centers):
    cut = mesh.section(plane_origin=[0, .766, 0], plane_normal=[0, 1, 0])
    loops = [] if cut is None else [cut.vertices[e.points][:, [0, 2]] for e in cut.entities]
    result = []
    for center in centers:
        radius = radius_mm(loops, center)
        result.append(None if radius is None else (radius - 9.980) * 1000)
    return result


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
    else:
        scene = trimesh.load_scene(io.BytesIO(blob), file_type='glb', process=False)
    mesh = scene.to_mesh()
    return dict(sha256=digest(blob), source_axes=[r['name'] for r in ref['bushings']],
                nominal_clearance_um=section(mesh, centers.round(3)),
                bounds_clearance_um=section(mesh, centers))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('candidate', type=Path, help='Registered GLB or OBJ ZIP in metres')
    print(json.dumps(check(parser.parse_args().candidate), allow_nan=False, indent=2))
