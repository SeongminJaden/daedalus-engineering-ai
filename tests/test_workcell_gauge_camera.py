import pytest

from scripts.review_workcell_gauge_camera import controls, summarize


def test_visibility_transitions_count_only_visible_changes():
    result = summarize([dict(view="control", transitions={"visible_to_occluded": 2,
        "target_miss_to_visible": 3, "visible_to_visible": 4, "occluded_to_target_miss": 5},
        max_paired_visible_depth_error_mm=.1)])[0]
    assert (result["lost_visible"], result["gained_visible"]) == (2, 3)


def test_registered_gauge_camera_controls():
    cases = controls()["cases"]
    assert cases["source"]["gauge"]["status"] == cases["14"]["gauge"]["status"] == "no_surface_intrusion"
    assert cases["12"]["gauge"]["status"] == "surface_intrusion"
    assert len(cases["source"]["camera"]) == 3
    for row in cases["source"]["camera"]:
        assert row["lost_visible"] == row["gained_visible"] == 0
        assert row["max_paired_visible_depth_error_mm"] in (None, 0)
    assert len({r["candidate_sha256"] for r in cases.values()}) == 4
    shifted = cases["shifted"]["camera"]
    assert any(r["lost_visible"] or r["gained_visible"] or
               (r["max_paired_visible_depth_error_mm"] or 0) > 1 for r in shifted)
