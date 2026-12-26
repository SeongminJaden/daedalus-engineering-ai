import pytest

from scripts.gate_workcell_gauge_camera import controls, decide


def test_missing_camera_is_unresolved_and_intrusion_fails():
    r = dict(gauge=dict(status="no_surface_intrusion"), camera=[])
    assert decide(r)["decision"] == "unresolved"
    r["gauge"]["status"] = "surface_intrusion"
    assert decide(r)["decision"] == "fail"
    with pytest.raises(ValueError):
        decide(r, float("nan"))


def test_no_paired_depth_cannot_pass():
    row = dict(view="axial", transitions={"target_miss_to_target_miss": 49},
               lost_visible=0, gained_visible=0, max_paired_visible_depth_error_mm=None)
    r = dict(gauge=dict(status="no_surface_intrusion"), camera=[row])
    assert decide(r)["views"]["axial"] == "unresolved"
    with pytest.raises(ValueError, match="Duplicate"):
        decide(dict(r, camera=[row, row]))
    row["transitions"] = {"visible_to_visible": 1}
    row["max_paired_visible_depth_error_mm"] = 0.
    assert decide(r)["views"]["axial"] == "unresolved"


def test_registered_controls():
    cases = controls()["cases"]
    assert cases["source"]["gates"]["decision"] == cases["14"]["gates"]["decision"] == "pass"
    assert cases["12"]["gates"]["gauge"] == cases["12"]["gates"]["camera"] == "fail"
    assert cases["shifted"]["gates"]["decision"] == "fail"
