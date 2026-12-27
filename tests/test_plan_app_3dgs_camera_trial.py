import json

import pytest
from pathlib import Path

from scripts import plan_app_3dgs_camera_trial as study


def test_local_camera_preflight_is_not_app_execution():
    result = study.plan()
    archive = Path(__file__).resolve().parents[1] / "docs/physical_ai/app-3dgs-camera-plan-v1.json"
    assert result == json.loads(archive.read_bytes())
    assert result["splats"] == 378 and len(result["views"]) == 2
    assert all(v["in_frame_centers"] == 378 and v["min_depth_m"] > .01 for v in result["views"])
    assert "camera_file_format_unverified" in result["blockers"]
    assert not result["execution_verified"] and not result["spending_authorized"]


def test_observability_is_local_and_bound_to_input():
    result = study.plan(include_observability=True)
    archive = Path(__file__).resolve().parents[1] / "docs/physical_ai/app-3dgs-camera-observability-plan-v1.json"
    expected = json.loads(archive.read_bytes())
    assert result["source_sha256"] == expected["source_sha256"]
    for view, groups in result["observability"]["views"].items():
        assert groups["guard"]["condition"] > groups["plate"]["condition"]
        assert groups["all"]["rank"] == 7
        for name, row in groups.items():
            saved = expected["observability"]["views"][view][name]
            assert row["rank"] == saved["rank"]
            assert row["singular_px_per_scaled_step"] == pytest.approx(saved["singular_px_per_scaled_step"])
    assert not result["execution_verified"] and not result["spending_authorized"]


def test_stereo_preflight_keeps_service_blockers():
    result = study.plan(include_stereo=True)
    guard = result["stereo_control"]["results"]["first_view_shifted"]["guard"]
    assert guard["rms_position_mm"] > 4
    assert "camera_file_format_unverified" in result["blockers"]
    assert not result["execution_verified"]
