import json
import os
from pathlib import Path

import pytest


@pytest.fixture(scope="module")
def study():
    from projects.manipulator import embodiment_terminal_strip_transfer
    return embodiment_terminal_strip_transfer


def test_choice_precedes_transfer_and_rejects_tamper(study):
    dev = study.io.pinned(study.CHOICE)
    seal = study.freeze(dev)
    assert seal["body"]["choice"] == "40x80x3.56"
    assert seal["body"]["goals_m"] == [[.451,.186,.033],[.451,.200,.033]]
    assert seal["sha256"] == study.io.digest(seal["body"])
    dev["selected"] = "50x70x3.5"
    with pytest.raises(ValueError, match="choice"):
        study.freeze(dev)


def test_own_releases_and_full_required_roster(study):
    path = os.getenv("TERMINAL_STRIP_REPORT")
    report = json.loads(Path(path).read_text()) if path else study.audit()
    protocol = report["protocol"]["body"]
    assert len(set(protocol["releases"].values())) == 2
    for name, case in report["cases"].items():
        assert study.io.digest(case["start"]) == protocol["releases"][name]
        assert case["required"] == 2 and len(case["trials"]) == 2
        passes = 0
        for goal, leg in zip(protocol["goals_m"], case["trials"], strict=True):
            assert leg["goal_m"] == goal
            if leg["run"] is None:
                assert leg["status"] != "passed"
                continue
            r = leg["run"]
            assert min(leg["spacing_m"].values()) >= .004
            assert study.io.digest(r["trace"]) == r["trace_sha256"]
            assert all(r["trace"][0][k] == v for k,v in case["start"].items())
            peak = max(abs(t) for row in r["trace"] if row["command"] for t in row["command"]["requested_nm"])
            stress = max(x["stress_pa"] for x in r["beam"])
            passed = (all(r["checks"].values()) and peak <= protocol["caps"]["requested_torque_nm"]
                      and stress <= protocol["caps"]["stress_pa"] and case["identity"]["mass_kg"] <= protocol["caps"]["mass_kg"])
            assert passed == (leg["status"] == "passed")
            passes += int(passed)
        assert passes == case["passed"]
    assert report["selected_passed"] == (report["cases"][protocol["choice"]]["passed"] == 2)
