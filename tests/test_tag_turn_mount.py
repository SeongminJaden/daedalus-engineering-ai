import pytest

from scripts import tag_turn_mount as study


def test_limiting_ray_and_sensor_edge():
    low, high = study.window(-.03, .001, .5, .035, 1/6)
    assert low/6 - 5*.031/6 == pytest.approx(.035)
    assert high+.031 == pytest.approx(.5)
    assert study.window(-.03, .001, .2, .035, 1/6) is None
    with pytest.raises(ValueError):
        study.window(-.03, .001, .5, .035, 0)


def test_interior_views_clear_and_exterior_controls_fail_differently():
    result = study.report()
    lo, hi = result["open_window_m"]
    assert lo < .4 < hi
    checks = result["checks"]
    assert [c["eligible"] for c in checks] == [False, True, True, True, False]
    assert checks[0]["outside"] == 0 and checks[0]["visible"] < 324
    assert checks[-1]["outside"] > 0
