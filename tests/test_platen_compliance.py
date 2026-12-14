"""Closed-form checks for the vertical roller spring calculation."""
import numpy as np
import pytest

from scripts.measure_platen_compliance import reactions


def test_middle_crown_engages_neighbors_only_after_gap_closes():
    lanes = [np.array([[x, y]]) for x, y in [(-50., 0.), (0., .4), (50., 0.)]]
    assert reactions(lanes, .2)["shares"] == pytest.approx([0., 1., 0.])
    # Full travel of 1 mm gives a common outer compression of (1 - .4)/3.
    assert reactions(lanes, 1.)["shares"] == pytest.approx([.2, .6, .2])
    with pytest.raises(ValueError, match="travel"):
        reactions(lanes, 0.)


def test_offset_load_and_unreachable_equilibrium():
    lanes = [np.array([[x, 0.]]) for x in (-30., 50.)]
    result = reactions(lanes, 1.)
    assert result["shares"] == pytest.approx([.625, .375])
    assert np.tan(np.radians(result["pitch_deg"])) == pytest.approx(.25/80)
    with pytest.raises(ValueError, match="moment"):
        reactions(lanes[1:], 1.)
