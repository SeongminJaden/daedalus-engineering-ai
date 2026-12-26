import pytest

from scripts.screen_workcell_pin_separation import minimum_gap, control

BOX = [[0,0,0],[1,1,1]]
STATIC = ("static",[0],[[0,0,0]])


def test_crossing_and_nonzero_gap():
    crossing = ("linear",[0,1],[[3,0,0],[-3,0,0]])
    result = minimum_gap(BOX,BOX,STATIC,crossing)
    assert result["minimum_gap_mm"] == 0
    assert result["time_s"] == pytest.approx(1/3)
    diagonal = ("linear",[0,1],[[3,3,0],[2,2,0]])
    result = minimum_gap(BOX,BOX,STATIC,diagonal)
    assert result["minimum_gap_mm"] == pytest.approx(1000*2**.5)
    assert result["time_s"] == 1


def test_reject_invalid_tracks():
    with pytest.raises(ValueError):
        minimum_gap(BOX,BOX,STATIC,("linear",[1,0],[[0,0,0],[1,0,0]]))


def test_frozen_gap_can_match_while_relative_motion_is_wrong():
    result = control()
    assert result["identical"]["max_relative_translation_error_mm"] == 0
    frozen = result["frozen"]
    assert frozen["source"]["minimum_gap_mm"] == frozen["candidate"]["minimum_gap_mm"]
    assert frozen["max_relative_translation_error_mm"] == pytest.approx(30)
