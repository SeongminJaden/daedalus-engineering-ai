from fractions import Fraction
import json
from pathlib import Path

import pytest

from projects.manipulator.embodiment_riser_bracket_adjustment import screen, study


def test_archived_comparison_and_controls():
    archive = Path(__file__).resolve().parents[1] / "docs/physical_ai/embodiment-riser-bracket-adjustment-v1.json"
    result = study()
    assert json.loads(archive.read_text()) == result
    for case, gap, interference in (
        ("fixed", .25, .25), ("adjustable", .035, .035),
        ("limited_travel_control", .10, .05), ("exact_measurement_control", .025, .025)
    ):
        residual = result[case]["residuals"]
        assert residual["gap"]["maximum_mm"] == gap
        assert residual["interference"]["maximum_mm"] == interference


def test_witnesses_match_discrete_exhaustive_replay():
    result = screen((-.20, .24), .08, .19, .21, .02)
    assert result["effective_travel_mm"] == [-.16, .16]
    commands = [Fraction(i, 100) for i in range(-16, 17, 8)]
    outcomes = []
    for i in range(-20, 25):
        true = Fraction(i, 100)
        for j in range(-2, 3):
            measured = true + Fraction(j, 100)
            nearest = min(abs(measured-c) for c in commands)
            outcomes.extend(true-c for c in commands if abs(measured-c) == nearest)
    for side, bound in (("gap", max(outcomes)), ("interference", -min(outcomes))):
        record = result["residuals"][side]
        witness = record["witness"]
        true, measured, command = (Fraction(str(witness[key])) for key in
                                   ("true_mismatch_mm", "measured_mm", "command_mm"))
        assert Fraction(str(record["maximum_mm"])) == bound
        assert abs(true-measured) <= Fraction(2, 100)
        assert command in commands and abs(measured-command) == min(abs(measured-c) for c in commands)
        assert Fraction(str(witness["signed_residual_mm"])) == true-command


def test_unreachable_sign_and_invalid_settings():
    result = screen((1, 2), .5, 0, 0, 0)
    assert result["residuals"]["interference"] == {"maximum_mm": 0, "witness": None}
    for inputs in [((1, 0), 1, 0, 0, 0), ((0, 1), 0, 0, 0, 0),
                   ((0, 1), 1, 0, -1, 0), ((0, 1), .0001, 1, 1, 0)]:
        with pytest.raises(ValueError):
            screen(*inputs)
