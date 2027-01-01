import numpy as np
import pytest

from scripts.web_bearing_housing import clearance, read_glb, source


def test_stop_and_seat():
    pytest.importorskip("build123d")
    mesh = read_glb(source())
    np.testing.assert_allclose(clearance(mesh), [-5000, 15, 15], atol=1.1, rtol=0)
    assert np.all(clearance(mesh.apply_translation([0.000020, 0, 0])) < 0)
