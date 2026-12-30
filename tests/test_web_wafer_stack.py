import io

import numpy as np
import pytest
import trimesh

from scripts.web_wafer_stack import build, gaps


def test_blade_probes():
    raw = build()
    scene = trimesh.load_scene(io.BytesIO(raw), file_type='glb', process=False)
    assert len(scene.graph.nodes_geometry) == 25
    assert len(scene.geometry) == 2
    assert all(mesh.is_volume for mesh in scene.geometry.values())
    t = scene.to_mesh().triangles * 1000
    assert len(t) == 614400
    for x in (1.1, 135.):
        actual = gaps(t, x, .6)
        expected = np.full((24, 2), .2125)
        sag = .25 * (1 - (x*x + .6**2) / 150**2)
        expected[11, 1] -= sag
        expected[12, 0] += sag
        np.testing.assert_allclose(actual, expected, atol=.00025)
        np.testing.assert_array_equal(actual > 0, expected > 0)
    shifted = gaps(t, 135., .6, offset=.25)
    np.testing.assert_allclose(shifted[0], [.4625, -.0375], atol=1e-6)
    with pytest.raises(ValueError, match='25 distinct'):
        gaps(t[t[:, :, 1].max(1) < 239], 1.1, .6)
