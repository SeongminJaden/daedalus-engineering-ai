import json
import math
import os
from pathlib import Path

import pytest


@pytest.fixture(scope="module")
def study():
    from projects.manipulator import embodiment_light_guide_wall_variation
    return embodiment_light_guide_wall_variation


@pytest.fixture(scope="module")
def report(study):
    path = os.getenv("LIGHT_GUIDE_WALL_REPORT")
    return json.loads(Path(path).read_text()) if path else study.audit()


def test_nominal_control_and_actual_wall_masses(study, report):
    nominal = study.io.pinned(study.NOMINAL)
    assert report["sources"][study.NOMINAL[0]] == study.NOMINAL[1]
    assert report["nominal_trace_sha256"] == [leg["run"]["trace_sha256"] for leg in nominal["legs"]]
    for key in ("payload_kg", "caps", "limits", "model_sha256", "fixture_seal", "rates_hz", "deadlines_s"):
        assert report[key] == nominal[key]
    assert [case["wall_mm"] for case in report["cases"]] == [3.55, 3.57]
    release_hashes = {study.io.digest(nominal["release"])}
    for case in report["cases"]:
        t = case["wall_mm"]/1000
        beam = case["properties"]["beam"]
        area = .04*.08 - (.04 - 2*t)*(.08 - 2*t)
        assert math.isclose(beam["mass_kg"], 2700*area*beam["length_m"])
        assert math.isclose(case["identity"]["mass_kg"] - nominal["identity"]["mass_kg"],
                            beam["mass_kg"] - nominal["properties"]["beam"]["mass_kg"])
        assert case["identity"]["arm_sha256"] == case["properties"]["design_sha256"]
        release_hashes.add(study.io.digest(case["release"]))
    assert len(release_hashes) == 3


def test_handoffs_and_gates(study, report):
    nominal = study.io.pinned(study.NOMINAL)
    for case in report["cases"]:
        state = {k: nominal["commissioning"]["movement"]["trace"][0][k] for k in study.base.STATE}
        for name in ("movement", "hold"):
            phase = case["commissioning"][name]
            assert all(phase["trace"][0][k] == state[k] for k in state)
            assert study.io.digest(phase["trace"]) == phase["trace_sha256"]
            state = {k: phase["trace"][-1][k] for k in state}
        assert state == case["release"]
        for leg, control in zip(case["legs"], nominal["legs"], strict=True):
            assert leg["goal_m"] == control["goal_m"] and leg["start"] == state
            if state is None:
                assert leg["status"] == "blocked" and leg["decision"] is None and leg["run"] is None
                continue
            run = leg["run"]
            assert all(run["trace"][0][k] == state[k] for k in state)
            assert study.io.digest(run["trace"]) == run["trace_sha256"]
            stress = max(row["stress_pa"] for row in run["beam"])
            torque = max(abs(v) for r in run["trace"] if r["command"] for v in r["command"]["requested_nm"])
            assert (stress, torque) == (run["stress_pa"], run["peak_requested_nm"])
            passed = (all(run["checks"].values()) and torque <= report["caps"]["requested_torque_nm"]
                      and stress <= report["caps"]["stress_pa"] and case["identity"]["mass_kg"] <= report["caps"]["mass_kg"])
            state = {k: run["trace"][-1][k] for k in study.base.STATE} if passed else None
            assert leg["result"]["handoff"] == state
        assert case["route_passed"] == (state is not None)
    assert report["all_sampled_walls_pass"] == all(case["route_passed"] for case in report["cases"])


def test_refuses_additional_wall(study):
    with pytest.raises(ValueError, match="outside"):
        study.replay(3.58, None, None, None, None, None, None)
