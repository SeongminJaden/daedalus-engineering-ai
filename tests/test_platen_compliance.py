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


def test_third_contact_searches_every_vertex_of_free_roller():
    from scripts.measure_platen_compliance import third_contact
    lanes = [np.array([[-51., -.8], [-49., -.75]]), np.array([[1., 0.]]), np.array([[51., 0.]])]
    # The load line must lie between supporting crowns.
    with pytest.raises(ValueError, match="bracketing"):
        third_contact(lanes, 0.)
    lanes[1][0, 0] = -1.
    lanes[0][0, 1] = -.76
    transition = third_contact(lanes, 0.)
    # Leftmost vertex closes first despite starting farther below the plane.
    assert transition["entering_index"] == 0
    travel = transition["full_load_travel_mm"]
    assert travel == pytest.approx(.76 / (51/52 + 50*50/52**2))
    assert reactions(lanes, travel*.99)["shares"][0] == 0
    assert reactions(lanes, travel*1.01)["shares"][0] > 0
