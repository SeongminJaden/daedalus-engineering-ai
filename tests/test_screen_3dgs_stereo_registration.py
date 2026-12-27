import json
from pathlib import Path

import numpy as np
import pytest

from scripts import screen_3dgs_stereo_registration as study


def test_triangulation_identity_and_degenerate_baseline():
    rig = study.camera.RIG
    views = rig["cameras"]
    points = np.array([[0., 0., .05], [.04, -.02, .1]])
    pixels = np.stack([study.camera.project_points(points, v, rig)[1] for v in views])
    np.testing.assert_allclose(study.triangulate(pixels, views, rig), points, atol=1e-12)
    with pytest.raises(ValueError, match="Degenerate"):
        study.triangulate(np.stack([pixels[0], pixels[0]]), [views[0], views[0]], rig)


def test_miscalibration_can_hide_behind_small_reprojection_error():
    result = study.audit()
    archive = Path(__file__).resolve().parents[1] / "docs/physical_ai/web-3dgs-stereo-registration-v1.json"
    expected = json.loads(archive.read_bytes())
    for condition, groups in result["results"].items():
        for group, row in groups.items():
            assert row["rms_position_mm"] == pytest.approx(
                expected["results"][condition][group]["rms_position_mm"], abs=1e-9)
    wrong = result["results"]["first_view_shifted"]["guard"]
    assert wrong["rms_position_mm"] > 4 and wrong["rms_reprojection_px"] < .1
    assert result["results"]["matched"]["all"]["max_position_mm"] < 1e-8
