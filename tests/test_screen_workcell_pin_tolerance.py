import pytest
from scripts import screen_workcell_pin_tolerance as study


def test_bound_and_unresolved():
    assert study.bound(4., 1., 1., 1.) == dict(status="guaranteed_positive", lower_um=1.)
    assert study.bound(2., 1., 1., 1.) == dict(status="positive_not_guaranteed", lower_um=-1.)
    assert study.bound(None, 1., 1., 1.)["status"] == "unresolved"
    assert study.bound(-9980., 0., 0., 1.)["status"] == "unresolved"
    with pytest.raises(ValueError):
        study.bound(1., float("nan"), 0., 0.)


def test_synthetic_control_and_unbound():
    control = study.control()["measurement"]
    assert control["summaries"]["source"][0]["guaranteed_positive"] == 36
    assert control["summaries"]["candidate"][20]["positive_not_guaranteed"] > 0
    with pytest.raises((ValueError, TypeError)):
        study.review({}, b"invalid", [1, 1, 1])
