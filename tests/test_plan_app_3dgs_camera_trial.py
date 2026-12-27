import json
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
