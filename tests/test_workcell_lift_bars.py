import numpy as np
import pytest

from scripts.workcell_lift_bars import bank, envelope


def test_common_adjustment_does_not_fix_conflicting_gaps():
    limits = np.tile([-20., 20., 20.], (3, 1))
    assert bank(limits)["parked"]["signed_margin_mm"] == [.1, .1]
    limits[1] = [-20.2, 20.2, 20.2]
    row = bank(limits)["parked"]
    assert row["feasible_offset_bounds_mm"] == [.1, -.1]
    assert row["max_common_width_mm"] == 9.6


def test_vertical_extremum_only_interferes_after_rotation():
    limits = np.array([[-20., 20., 20.25], [-20., 20., 20.]])
    rows = bank(limits)
    assert rows["parked"]["signed_margin_mm"] == [.1]
    assert rows["all_phases"]["signed_margin_mm"] == [-.15]


def test_clip_at_finger_tip_and_reject_missing_surface():
    surface = np.array([[[19., 780, -100], [21., 780, 0], [19., 779, -100]]])
    np.testing.assert_allclose(envelope(surface, count=1), [[19., 20., 400.25**.5]], atol=1e-10)
    with pytest.raises(ValueError):
        envelope(surface, count=2)
