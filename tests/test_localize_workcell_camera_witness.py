import pytest

from scripts.localize_workcell_camera_witness import localize, select
from scripts.review_web_high_detail_receipt import control_candidate
from scripts.check_complex_workcell_bore_resolution import PINS


def test_select_distinguishes_visibility_and_depth():
    rows = [
        dict(ray_index=2, source_state="visible", candidate_state="visible", depth_error_mm=.2),
        dict(ray_index=1, source_state="visible", candidate_state="occluded", depth_error_mm=None),
        dict(ray_index=0, source_state="visible", candidate_state="visible", depth_error_mm=.2),
    ]
    assert select(rows, "depth")["ray_index"] == 0
    assert select(rows, "visibility")["ray_index"] == 1
    assert select(rows[:1], "visibility") is None
    with pytest.raises(ValueError):
        select(rows, "other")


def test_shifted_control_matches_registered_screen():
    _, candidate = control_candidate(True)
    result = localize(tuple(PINS)[1], candidate, "bushing-0-0", "axial", "depth")
    assert result["status"] == "sampled"
    witness = result["witness"]
    assert witness["ray_index"] == 32
    assert witness["depth_error_mm"] == pytest.approx(.04400331944570679)
    assert witness["source_state"] == witness["candidate_state"] == "visible"
    assert len(witness["source_hit_m"]) == 3
    with pytest.raises(ValueError):
        localize(tuple(PINS)[1], candidate, "unknown", "axial", "depth")
