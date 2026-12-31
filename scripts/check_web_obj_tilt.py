"""Compare the archived WEB OBJ and local GLB at fixed bushing axes."""
from hashlib import sha256
from pathlib import Path
import sys

import numpy as np
import trimesh

from scripts.check_workcell_tilted_gauge import POSES, gauge
from scripts.check_workcell_usdz_pin import clearance
from scripts.compare_complex_bore_return import load, mesh_at
from scripts.compare_complex_camera_pair import source_bytes


def compare(archive):
    if sha256(archive.read_bytes()).hexdigest() != '0149df2ca92f3a1a9baecc38459ec5f03b002bcd768e963abf929a942f7df226':
        raise ValueError('Expected the December 29 high-detail OBJ archive')
    source = load(source_bytes('complex-workcell-002.glb'))
    output = trimesh.load_scene(archive, process=False, group_material=False, split_objects=True)
    names = sorted(n for n in source.graph.nodes_geometry if n.startswith('bushing-'))
    if len(names) != 36 or set(source.graph.nodes_geometry) != set(output.graph.nodes_geometry):
        raise ValueError('Unexpected component names')
    rows = []
    for name in names:
        a, b = mesh_at(source, name), mesh_at(output, name)
        center = a.bounds.mean(axis=0)
        for tilt, azimuth in POSES:
            pair = []
            for mesh in (a, b):
                result = gauge(mesh.triangles, center, tilt, azimuth)['clearance_um']
                cross_check = clearance(mesh.vertices, mesh.faces, center, tilt, azimuth)
                np.testing.assert_allclose(result, cross_check, atol=1e-7, rtol=0)
                pair.append(result)
            rows.append((tilt, azimuth, *pair))
    return np.array(rows)


if __name__ == '__main__':
    rows = compare(Path(sys.argv[1]))
    print('tilt_deg count source_range_um output_range_um max_change_um sign_changes')
    for tilt in np.unique(rows[:, 0]):
        a, b = rows[rows[:, 0] == tilt, 2:].T
        print(tilt, len(a), a.min(), a.max(), b.min(), b.max(),
              np.max(abs(a-b)), np.count_nonzero(np.sign(a) != np.sign(b)))
