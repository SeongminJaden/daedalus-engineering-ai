import json
from pathlib import Path

import numpy as np
import pytest
from scripts import screen_3dgs_camera_calibration as study


def test_pinhole_translation_and_camera_basis():
    camera = dict(eye=[0, 0, 0], target=[0, 0, -1], up=[0, 1, 0])
    rig = dict(fx=110., fy=110., cx=48., cy=48.)
    _, rotation = study.basis(camera)
    np.testing.assert_allclose(rotation @ rotation.T, np.eye(3), atol=1e-12)
    _, original = study.project_points([[0, 0, -2]], camera, rig)
    moved = dict(camera, eye=[.01, 0, 0], target=[.01, 0, -1])
    _, shifted = study.project_points([[0, 0, -2]], moved, rig)
    np.testing.assert_allclose(original, [[48, 48]])
    np.testing.assert_allclose(shifted-original, [[-.55, 0]], atol=1e-12)
    with pytest.raises(ValueError, match="near plane"):
        study.project_points([[0, 0, 1]], camera, rig)
    with pytest.raises(ValueError, match="parallel"):
        study.basis(dict(camera, up=[0, 0, 1]))


def test_synthetic_projection_matches_archive():
    result = study.audit()
    archive = Path(__file__).resolve().parents[1] / "docs/physical_ai/web-3dgs-camera-calibration-v1.json"
    assert result == json.loads(archive.read_bytes())
    assert not result["service_result_verified"]
    for view in result["results"].values():
        assert view["identity_pixel_error"] == 0
        assert .5 < view["guard_center_rms_px"] < 1
        assert view["perturbed_rgb_mae"] > 0
