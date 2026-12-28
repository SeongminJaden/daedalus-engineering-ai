import math

import pytest

from scripts.screen_tag_turn_interpolation import report


def test_step_can_match_every_key_and_miss_moving_midpoints():
    r = report()
    assert r["key_error_px"] == pytest.approx([0.] * 5, abs=1e-10)
    assert r["midpoint_s"] == [.125, .375, .625, .875]
    # Independently project a 15 degree planar rotation in image coordinates.
    radius = r["projected_radius_px"]
    angle = math.radians(15)
    delta = math.dist((radius, 0), (radius*math.cos(angle), radius*math.sin(angle)))
    assert delta > 10
    assert r["step_error_px"] == pytest.approx([0, delta, delta, delta], abs=1e-5)
