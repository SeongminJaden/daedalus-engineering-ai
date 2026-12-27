import numpy as np
import pytest

from scripts import screen_beta_lift_phase_uncertainty as study


def test_bounds_include_interior_alignment_and_unknown():
    result = study.bounds([[.4, .6]], [[.1, .3]], .5)
    assert result["maximum"]["overlap_s"] == pytest.approx(.2)
    assert result["maximum"]["offset_s"] == pytest.approx(.3)
    assert result["minimum"]["overlap_s"] == 0
    assert study.bounds(None, [], .05)["status"] == "unresolved"
    assert study.bounds([], [], 0)["minimum"]["overlap_s"] == 0
    with pytest.raises(ValueError):
        study.bounds([[.5, .8], [.7, .9]], [], .1)
    with pytest.raises(ValueError):
        study.bounds([], [], float("nan"))


def test_multiple_intervals_bound_dense_clock_samples():
    a, b = [[.1, .3], [.6, .9]], [[.2, .4], [.7, .8]]
    result = study.bounds(a, b, .25)
    for offset in np.linspace(-.25, .25, 1001):
        value = sum(max(0, min(x[1], y[1]+offset)-max(x[0], y[0]+offset)) for x in a for y in b)
        assert result["minimum"]["overlap_s"]-1e-12 <= value <= result["maximum"]["overlap_s"]+1e-12


def test_synthetic_time_warp_and_receipt_guards():
    report = study.controls()
    assert not report["service_result"]
    assert report["identity"]["supplied"]["meets_requirement"]
    assert not report["delayed"]["supplied"]["meets_requirement"]
    assert report["advanced"]["supplied"]["meets_requirement"]
    source, _ = study.build()
    with pytest.raises(ValueError):
        study.review_web({}, source)
    assert study.review_app({}, {}, b"{}", source, "2026-12-27T19:00:00+09:00")["measurement"] is None
