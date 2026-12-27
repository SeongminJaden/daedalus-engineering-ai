import pytest

from scripts import compare_web_bushing_seat_pixels as study


def test_shared_rays_distinguish_authored_offset_from_identity():
    plan = study.plan()
    control, changed = plan["identity_control"], plan["authored_control"]
    assert sum(control["transitions"].values()) == study.GRID**2
    assert control["max_paired_visible_depth_error_mm"] == 0
    assert changed["transitions"]["visible_to_target_miss"] > 0
    assert changed["transitions"]["target_miss_to_visible"] > 0
    assert changed["paired_visible_rays"] > 0 and not plan["service_result"]


def test_review_requires_matching_web_receipt():
    with pytest.raises(ValueError):
        study.review(dict(track="app"), study.case.build())
