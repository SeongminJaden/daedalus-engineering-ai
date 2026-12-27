import pytest
from scripts import review_label_roll_jaw_sync as review


def test_delayed_jaw_has_same_endpoints_but_off_center():
    result = review.controls()
    identity, delayed = result["identity"], result["delayed_right"]
    assert identity["max_error_mm"] == 0
    assert delayed["status"] == "compared"
    assert delayed["max_error_mm"] == pytest.approx(6.5, abs=1e-5)
    assert delayed["seconds_over_threshold"] > 0
    assert delayed["samples"][0]["error_mm"] == delayed["samples"][-1]["error_mm"] == 0


def test_missing_animation_is_unresolved():
    _, static = review.build()
    assert review.compare(static)["status"] == "unresolved"
