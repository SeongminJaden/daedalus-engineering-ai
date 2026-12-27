import json
from pathlib import Path

import numpy as np
import pytest

from scripts.raster_shutter_visibility import CAMERA_TARGET, audit, raster_depth


def test_perspective_depth_and_invalid_inputs():
    eye = np.array([0., 0., 1.])
    forward = np.asarray(CAMERA_TARGET) - eye
    forward /= np.linalg.norm(forward)
    right = np.cross(forward, [0., 1., 0.])
    right /= np.linalg.norm(right)
    up = np.cross(right, forward)
    shape = np.array([[-.02, .02], [.02, .02], [0., -.02]])
    def triangle(z):
        return eye + z * (forward + shape[:, :1]*right + shape[:, 1:]*up)
    near, far = triangle(1.), triangle(2.)
    crop = (620, 340, 660, 380)
    a = raster_depth([far, near], eye, crop, 2)
    b = raster_depth([near, far], eye, crop, 2)
    assert np.array_equal(a, b)
    assert np.isfinite(a).any()
    assert np.allclose(a[np.isfinite(a)], 1.)
    assert np.isinf(raster_depth([], eye, crop, 1)).all()
    with pytest.raises(ValueError):
        raster_depth([near], eye, crop, 0)
    with pytest.raises(ValueError):
        raster_depth([triangle(-1.)], eye, crop, 1)


def test_registered_raster_matches_archive_and_shutter_control():
    recorded = json.loads((Path(__file__).resolve().parents[1] /
                           "docs/physical_ai/shutter-raster-visibility-v1.json").read_text())
    actual = audit()
    assert actual == recorded
    for row in actual["rows"]:
        assert row["target_samples"] == row["scene_blocked"] + row["shutter_blocked"] + row["visible"]
        if row["time_s"] == .5 and row["view"] == "elevated":
            assert row["shutter_blocked"] == row["target_samples"] > 0
        else:
            assert row["visible"] == row["target_samples"] > 0
