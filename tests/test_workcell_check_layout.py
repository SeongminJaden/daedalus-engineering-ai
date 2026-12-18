import json

import numpy as np
import pytest

from scripts.workcell_check_layout import CORNERS, ROOT, envelope, study


def test_rectangle_bounds_affine_error_and_rejects_extrapolation():
    rng = np.random.default_rng(36)
    points = rng.uniform(CORNERS.min(axis=0), CORNERS.max(axis=0), size=(200,2))
    for _ in range(10):
        matrix = np.eye(2)+rng.normal(size=(2,2))*.0002
        result = envelope(points, lambda x: x @ matrix+[.0001,-.0003])
        assert result["maximum_um"] <= max(result["corners_um"])
    with pytest.raises(ValueError, match="outside"):
        envelope(np.array([[1.01,-.5]]), lambda x:x)


def test_source_rotation_invisible_at_one_check():
    result = study((ROOT/"complex-workcell-001.glb").read_bytes(), candidate=True)
    assert result["source"] == result["visual"]
    row = result["source"]["rotation_about_check"]
    assert row["single_um"] == 0 and row["sign_changes"] == 40
    assert 226 < row["maximum_um"] <= max(row["corners_um"])


def test_perturbed_marker_matches_previous_full_calibration():
    report = json.loads((ROOT/"workcell-check-layout-v1.json").read_bytes())
    control = json.loads((ROOT/"workcell-frame-v1.json").read_bytes())
    assert report["visual_sha256"] == control["visual_sha256"]
    for name in ("source","visual"):
        old = control["cases"][-1][name]
        new = report[name]["perturbed_marker"]
        assert new["single_um"] == pytest.approx(old["third_datum_error_um"])
        assert new["largest_gap_change_um"] == pytest.approx(old["methods"]["two_point"]["max_gap_change_um"])
        assert new["single_um"] < new["farthest_um"] <= max(new["corners_um"])
