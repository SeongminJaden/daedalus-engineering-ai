import json
from pathlib import Path

import pytest

from scripts import audit_app_gripper_yaw as yaw
from scripts import audit_web_channel_phase as phase

DOCS = Path("docs/physical_ai")


def test_phase_delay_preserves_contract_but_loses_capture_sample():
    report = phase.audit()
    assert report == json.loads((DOCS / "web-channel-phase-control-v1.json").read_text())
    assert report["contract"]["status"] == "within_contract"
    assert report["motion"]["pin-00-0"]["max_error_mm"] == 0
    assert report["motion"]["pin-01-0"]["max_error_mm"] == pytest.approx(12, abs=.001)
    assert report["camera"]["lost_times_s"] == [.375]


def test_yaw_breaks_margin_even_when_centered_width_fits():
    report = yaw.audit()
    assert report == json.loads((DOCS / "app-gripper-yaw-control-v1.json").read_text())
    assert report["cases"]["0.0"]["margin_pass"]
    for angle in ("-1.0", "1.0"):
        assert not report["cases"][angle]["margin_pass"]
        assert report["cases"][angle]["minimum_gap_mm"] < 0


@pytest.mark.parametrize("angle", [float("nan"), 6])
def test_yaw_rejects_unregistered_input(angle):
    with pytest.raises(ValueError):
        yaw.screen([dict()], angle)
