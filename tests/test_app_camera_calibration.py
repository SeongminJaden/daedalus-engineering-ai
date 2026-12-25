import numpy as np
import pytest

from scripts.audit_app_camera_calibration import audit, camera, project, triangulate


def test_calibration_control_exposes_world_frame_bias():
    r = audit()
    assert r["results"]["identity"]["max_position_error_mm"] < 1e-8
    shifted = r["results"]["world_shift_10mm"]
    assert shifted["max_position_error_mm"] == pytest.approx(10.)
    assert shifted["max_reprojection_error_px"] < 1e-8


def test_degenerate_cameras_are_rejected():
    c = camera([0, -.5, .5], [0, 0, 0])
    pixel = project(c, [0, 0, 0])
    with pytest.raises(ValueError, match="Degenerate"):
        triangulate([c, c], [pixel, pixel])
    with pytest.raises(ValueError):
        camera([0, 0, 1], [0, 0, 0])
