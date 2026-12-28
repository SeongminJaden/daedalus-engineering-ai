import math

import pytest

from scripts import encoder_joint_readout as study


def test_signed_chord_matches_planar_forward_kinematics():
    for missing in (-800, 0, 2, 81, 82, 400, 800):
        q = math.tau * (204800 - missing) / 204800
        expected = math.dist((200, 0), (200 * math.cos(q), 200 * math.sin(q)))
        assert study.displacement(missing) == pytest.approx(expected, abs=1e-10)


def test_threshold_and_paired_clock_outcomes():
    result = study.report()
    n = result["max_missing_on_first_half_turn"]
    assert n == 81
    assert study.displacement(n) <= .5 < study.displacement(n + 1)
    rows = result["rows"]
    assert len(rows) == 20
    for r in rows:
        expected = r["scene"] == "source" or (r["exposure_us"] == 4.39 and r["offset_hz"] != 0)
        assert r["within_limit"] == expected
