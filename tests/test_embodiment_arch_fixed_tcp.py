import json

import pytest

from projects.manipulator import embodiment_arch_fixed_tcp as experiment


def test_arch_reproduction_and_calibration():
    archive = json.loads((experiment.bc.ROOT / "embodiment-arch-fixed-tcp-v1.json").read_text())
    assert archive == experiment.study()
    assert len(archive["rows"]) == 4
    for row in archive["rows"]:
        assert row["task"]["split"] == "held_out"
        assert len(row["sites"]) == 4
        for site in row["sites"]:
            stale, corrected = (site["cases"][key] for key in ("stale", "corrected"))
            assert not stale["within_goal_tolerance"]
            assert corrected["within_goal_tolerance"]
            assert stale["ik"]["success"] and corrected["ik"]["success"]
            assert abs(stale["setpoint_error_m"] - .020) < .0001
            assert corrected["setpoint_error_m"] <= .0001


def test_rejects_leakage_and_incomplete_roster():
    source = experiment.load(experiment.starts.BASELINE, experiment.starts.BASE_SHA)
    train = experiment.load(experiment.bc.TRAIN, experiment.TRAIN_SHA)
    train["episodes"][0]["task"]["family"] = "arch"
    with pytest.raises(ValueError, match="overlap"):
        experiment.heldout_rows(source, train)
    source["rows"].pop()
    with pytest.raises(ValueError, match="roster"):
        experiment.heldout_rows(source, train)
