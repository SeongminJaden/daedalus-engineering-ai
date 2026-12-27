import pytest

from scripts import screen_label_roll_motion_camera as camera
from scripts.prepare_workcell_label_roll_motion import build


def test_sampled_motion_changes_occlusion_and_view_choice():
    result = camera.audit()["views"]
    assert result["overhead"]["frozen"]["clear_samples"] == 0
    assert result["overhead"]["motion"][0]["clear_samples"] == 16
    assert result["oblique"]["motion"][-1]["clear_samples"] == 0
    assert {r["blocker"] for r in result["oblique"]["motion"][-1]["samples"]} == {"label-roll-jaw-right"}
    assert result["along_slot"]["motion"][-1]["clear_samples"] == 9
    assert all(r["status"] == "sampled" for v in result.values() for t in v["motion"] for r in t["samples"])


def test_time_outside_clip_is_rejected():
    motion, _ = build()
    with pytest.raises(ValueError, match="Time outside"):
        camera.offsets(motion, 2.01)
