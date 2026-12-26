import json
from pathlib import Path

from scripts.preflight_app_gripper_detail import audit


def test_preflight_is_local_and_reproducible():
    result = audit()
    assert result == json.loads(Path("docs/physical_ai/app-gripper-detail-preflight-v1.json").read_text())
    assert result["local_screen_pass"] and result["pose_count"] == 9
    assert result["selected"]["triangles"] == 2880
    assert result["live_credit_quote"] is None and result["app_result"] is None
    assert not result["app_entitlement_verified"]
