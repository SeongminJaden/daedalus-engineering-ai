import math

import pytest

from scripts.screen_tag_turn_clock import screen


def test_drift_and_held_landmark():
    r = 38.5582
    for fps, expected in [(15, False), (30, True), (60, True)]:
        result = screen(r, 1/fps)
        angle = math.radians(120/fps)
        assert result["linear_max_px"] == pytest.approx(math.dist((r,0), (r*math.cos(angle), r*math.sin(angle))))
        assert result["separates"] is expected
    assert not screen(r, 0, 11.)["separates"]


@pytest.mark.parametrize("offset", [-.01, .125, float("nan")])
def test_refuse_ambiguous_clock(offset):
    with pytest.raises(ValueError):
        screen(38., offset)
