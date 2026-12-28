import numpy as np
import pytest

from scripts import gripper_pad_pitch as study


def test_pitch_tradeoff_matches_fixed_grid_and_opposed_pair_bound():
    cases = study.report()["cases"]
    for name, expected in (("source", 7.5), ("single", 4.5), ("opposed", 1.5)):
        row = cases[name]
        assert row["fixed"]["max_length_mm"] == pytest.approx(expected, abs=.00002)
        assert row["adjustable"]["fits_4mm"] == (name != "opposed")
    assert cases["opposed"]["adjustable"]["pitch_mm"] == pytest.approx(19, abs=.00002)
    # Pads 3 and 4 can move toward one another by at most 1 mm in total.
    assert cases["opposed"]["adjustable"]["max_length_mm"] == pytest.approx(2.5, abs=.00002)


def test_endpoint_containment_under_both_position_errors():
    for blob in study.pads.controls().values():
        jaws = study.pads.teeth.jaw_sections(blob)
        result = study.optimize(*jaws, 1)
        for i in range(6):
            y = 75 + result["midpoint_shift_mm"] + (i - 2.5)*result["pitch_mm"]
            span = result["max_length_mm"]/2 + .25
            for side in jaws:
                assert y - span >= side[i, 0] - 1e-7
                assert y + span <= side[i, 1] + 1e-7


def test_missing_and_disjoint_support():
    jaw = study.pads.CENTERS[:, None] + np.array([-4, 4])
    assert study.optimize(jaw[:-1], jaw, 1)["status"] == "unresolved_correspondence"
    assert study.optimize(jaw+9, jaw, 1)["status"] == "no_common_center"
    with pytest.raises(ValueError):
        study.optimize(jaw, jaw, -1)
