import json

import numpy as np

from scripts.paired_surface_388 import ROOT
from scripts.prepare_app_stress_surface import make_surface
from scripts.surface_footprint_388 import footprint, inverse, uv_probes


def test_diagonal_and_ambiguous_uv_overlap():
    uv = np.array([[[0., 0.], [1., 0.], [1., 1.]], [[0., 0.], [1., 1.], [0., 1.]]])
    status, point = inverse(uv, uv, (2, 2))(0, 0)
    assert status == "unique"
    np.testing.assert_allclose(point, [.25, .25])
    assert inverse(uv, uv + np.array([[[0, 0]], [[1, 0]]]), (2, 2))(0, 0)[0] == "ambiguous"
    assert inverse(uv[:1], uv[:1], (2, 2))(0, 1)[0] == "uncovered"


def test_source_and_compressed_uv_layout():
    mesh = make_surface(32, 64)
    report = json.loads((ROOT / "surface-footprint-388-v1.json").read_bytes())
    assert footprint(mesh, list(uv_probes(mesh)), (31, 32)) == report["matched_source"]
    mesh.visual.uv *= .25
    damaged = footprint(mesh, list(uv_probes(mesh)), (31, 32))
    assert damaged["distant"] > 0 and damaged["uncovered"] > 0
    assert damaged["local"] == 0


def test_ignore_zero_weight_neighbours_and_wrap():
    mesh = make_surface(8, 64)
    centre = [(.125, .125, 0, .125, .125)]
    assert footprint(mesh, centre, (4, 4))["local"] == 1
    assert footprint(mesh, [(0., .125, 0, 0., .125)], (4, 4))["distant"] == 1
