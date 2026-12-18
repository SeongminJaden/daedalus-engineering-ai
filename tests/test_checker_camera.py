import numpy as np
import pytest

from scripts.checker_camera import camera, junctions

UV = np.array([[0.,0.],[1.,0.],[0.,1.],[1.,1.]])


def test_half_pixel_failure_and_recovery():
    red = 255.*(1-np.indices((32,32)).sum(axis=0)%2)
    np.testing.assert_allclose(camera(red, UV, 32, 0.), red)
    shifted = camera(red, UV, 32, .5)
    assert junctions(shifted)["unresolved"] == 61
    np.testing.assert_allclose(shifted[:-1,:-1], 127.5)
    for phase in (0., .25, .5):
        assert junctions(camera(red, UV, 64, phase))["correct"] == 961


def test_axis_swap_and_mirror_with_asymmetric_texture():
    red = np.arange(32*32).reshape(32,32)
    np.testing.assert_allclose(camera(red, UV[:,::-1], 32, 0.), red.T)
    np.testing.assert_allclose(camera(red, 1-UV, 32, 0.), red[::-1,::-1])
    broken = UV.copy()
    broken[3,1] -= .1
    with pytest.raises(ValueError):
        camera(red, broken, 32, 0.)


def test_pixel_average_matches_block_sum():
    red = np.random.default_rng(21).integers(0,256,(128,128))
    expected = red.reshape(32,4,32,4).mean(axis=(1,3))
    np.testing.assert_allclose(camera(red, UV, 32, 0.), expected)
