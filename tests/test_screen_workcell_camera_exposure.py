import numpy as np
import pytest

from scripts.screen_workcell_camera_exposure import moments


def test_stationary_and_linear_exposure():
    camera = dict(eye=[0,0,1], target=[0,0,0], up=[0,1,0],
                  width=1280, height=720, vfov_deg=50)
    static = ("static", np.array([0.]), np.array([[0.,0.,0.]]))
    linear = ("linear", np.array([0.,1.]), np.array([[0.,0.,0.],[.1,0.,0.]]))
    s = moments(static, [0,0,0], .5, .1, camera)
    m = moments(linear, [0,0,0], .5, .1, camera)
    focal = 720/(2*np.tan(np.deg2rad(50)/2))
    assert s["rms_spread_px"] < 1e-10
    assert m["rms_spread_px"] == pytest.approx(focal*.1*.1/np.sqrt(12))
    assert m["centroid_shift_px"] < 1e-10


def test_exposure_crossing_keyframe_and_invalid_interval():
    camera = dict(eye=[0,0,1], target=[0,0,0], up=[0,1,0])
    track = ("linear", np.array([0.,.5,1.]), np.array([[0,0,0],[.1,0,0],[0,0,0]]))
    assert moments(track, [0,0,0], .5, .2, camera)["centroid_shift_px"] > 0
    with pytest.raises(ValueError):
        moments(track, [0,0,0], 0, .1, camera)
    with pytest.raises(ValueError):
        moments(("linear", [0, 0], [[0,0,0],[1,0,0]]), [0,0,0], .5, .1, camera)
