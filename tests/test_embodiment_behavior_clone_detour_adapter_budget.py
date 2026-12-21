import json
from pathlib import Path

import pytest

from projects.manipulator import embodiment_behavior_clone_detour_adapter_budget as model


def test_mass_from_outer_minus_inner_and_invalid_closed_tube():
    assert model.tube_mass_g(60, 100, 2, 100, 2700) == pytest.approx((6000 - 56 * 96) * 100 * .0027)
    with pytest.raises(ValueError):
        model.tube_mass_g(60, 100, 30, 100, 2700)


def test_archive_and_thick_wall_budget_boundary():
    path = Path(__file__).resolve().parents[1] / "docs/physical_ai/embodiment-behavior-clone-detour-adapter-budget-v1.json"
    result = model.study()
    assert result == json.loads(path.read_text())
    assert len(result["candidates"]) == 3
    for row in result["candidates"]:
        cases = row["cases"]
        budget = row["minimum_combined_allowance_g"]
        assert budget == cases["thick"]["combined_allowance_g"]
        assert 0 < budget < cases["nominal"]["combined_allowance_g"] < cases["thin"]["combined_allowance_g"]
        for case in cases.values():
            assert case["trimmed_tube_mass_g"] + budget <= result["cap_g"]
        assert cases["thick"]["trimmed_tube_mass_g"] + budget + .001 > result["cap_g"]
