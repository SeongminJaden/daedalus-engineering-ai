import json
from pathlib import Path

import pytest

from scripts import audit_app_gripper_pitch as pitch
from scripts import audit_web_channel_step as step

DOCS = Path("docs/physical_ai")


def test_step_interpolation_is_not_accepted_as_linear():
    result = step.audit()
    assert result == json.loads((DOCS / "web-channel-step-control-v1.json").read_text())
    assert result["channel_contract"]["status"] == "within_contract"
    assert result["candidate_status"] == "unresolved_motion"
    assert max(r["error_mm"] for r in result["rows"]) == pytest.approx(15, abs=.001)


def test_pitch_reduces_height_engagement():
    result = pitch.audit()
    assert result == json.loads((DOCS / "app-gripper-pitch-control-v1.json").read_text())
    assert result["cases"]["0.0"]["engagement_pass"]
    for angle in ("-15.0", "15.0"):
        assert not result["cases"][angle]["engagement_pass"]
        assert result["cases"][angle]["minimum_overlap_mm"] < 2


def test_pitch_rejects_nonfinite():
    with pytest.raises(ValueError):
        pitch.screen([{}], float("nan"))
