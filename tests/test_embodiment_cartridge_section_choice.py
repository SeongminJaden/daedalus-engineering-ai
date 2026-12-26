import json
import os
from pathlib import Path

import pytest


@pytest.fixture(scope="module")
def study():
    from projects.manipulator import embodiment_cartridge_section_choice
    return embodiment_cartridge_section_choice


@pytest.fixture(scope="module")
def report(study):
    path = os.getenv("CARTRIDGE_SECTION_REPORT")
    return json.loads(Path(path).read_text()) if path else study.audit()


def test_own_plant_release_and_peak_witnesses(study, report):
    baseline, alternate = [report["cases"][k] for k in ("40x80x3.56","50x70x3.5")]
    assert baseline["identity"]["arm_sha256"] != alternate["identity"]["arm_sha256"]
    assert baseline["release_sha256"] != alternate["release_sha256"]
    assert alternate["identity"]["mass_kg"] < baseline["identity"]["mass_kg"]
    donor = study.io.pinned(study.ASPECT)
    assert report["candidate_release"] == donor["release"]
    for leg, goal in zip(alternate["legs"], report["goals_m"], strict=True):
        assert leg["goal_m"] == goal
        run = report["candidate_runs"][leg["trace_sha256"]]["run"]
        assert all(run["trace"][0][k] == v for k, v in donor["release"].items())
        assert run["trace_sha256"] == study.io.digest(run["trace"])
        assert run["trace"][-1]["tick"] == 16
        assert max(s["stress_pa"] for s in run["beam"]) == leg["metrics"]["stress_pa"]
        peak = max(abs(t) for r in run["trace"] if r["command"] for t in r["command"]["requested_nm"])
        assert peak == leg["metrics"]["peak_requested_nm"]


def test_failed_and_missing_prevent_selection(study, report):
    import copy
    cases = copy.deepcopy(report["cases"])
    for c in cases.values():
        c["legs"][0]["status"] = "failed"
    assert study.choose(cases, report["goals_m"]) is None
    for c in cases.values():
        c["legs"].pop(0)
    assert study.choose(cases, report["goals_m"]) is None


def test_lighter_section_rejected_on_both_stress_peaks(report):
    assert report["selected"] == "40x80x3.56"
    for leg in report["cases"]["50x70x3.5"]["legs"]:
        assert leg["metrics"]["stress_pa"] > report["caps"]["stress_pa"]
        assert leg["metrics"]["peak_requested_nm"] < report["caps"]["requested_torque_nm"]
        assert leg["metrics"]["error_m"] < report["limits"]["goal_limit_m"]
        assert leg["status"] == "failed"
