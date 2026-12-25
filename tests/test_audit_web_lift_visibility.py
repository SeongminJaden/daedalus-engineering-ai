import numpy as np
import pytest

from scripts.audit_web_lift_visibility import compare, lift_mm
from scripts.prepare_complex_workcell_motion import build


def test_lift_is_relative_to_clip_start():
    track = ("linear", np.array([0., .5, 1.]),
             np.array([[0., 2., 0.], [0., 2.03, 0.], [0., 2., 0.]]))
    assert lift_mm(track, .25) == pytest.approx(15.)
    assert lift_mm(None, .5) is None


def test_frozen_motion_cannot_supply_raised_visible_rays():
    source, frozen = build()
    same = compare(source, times=(.5,))
    stopped = compare(frozen, times=(.5,))
    assert same["status"] == stopped["status"] == "measured"
    assert all(r["source_visible_raised"] == r["supplied_visible_raised"] for r in same["rows"])
    assert any(r["source_visible_raised"] > 0 for r in stopped["rows"])
    assert all(r["supplied_visible_raised"] == 0 for r in stopped["rows"])
    assert all(r["rays"] == 25 for r in stopped["rows"])


def test_invalid_threshold_rejected():
    with pytest.raises(ValueError):
        compare(b"", threshold_mm=float("nan"))
