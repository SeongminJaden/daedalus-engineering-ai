import json
import math
import os
from pathlib import Path

import pytest


@pytest.fixture(scope="module")
def report():
    from projects.manipulator import embodiment_light_guide_intermediate as study
    path = os.getenv("LIGHT_GUIDE_INTERMEDIATE_REPORT")
    return json.loads(Path(path).read_text()) if path else study.audit()


def test_physical_geometry_and_comparison(report):
    from projects.manipulator import embodiment_light_guide_intermediate as study
    assert tuple(report["section_mm"]) == (40, 80, 3.56)
    beam = report["properties"]["beam"]
    area = (.04 * .08) - (.04 - .00712) * (.08 - .00712)
    assert math.isclose(beam["mass_kg"], 2700 * area * beam["length_m"])
    control = study.io.pinned(study.parent.CONTROL)
    assert report["identity"]["arm_sha256"] != control["identity"]["arm_sha256"]
    for key in ("caps", "model_sha256", "deadlines_s", "fixture_seal", "payload_kg"):
        assert report[key] == control[key]
    assert report["control_witness_torque_3_6_nm"] > report["caps"]["requested_torque_nm"]


def test_gated_state_and_independent_torque_peak(report):
    from projects.manipulator import embodiment_light_guide_intermediate as study
    state = None
    for phase in (report["commissioning"]["movement"], report["commissioning"]["hold"]):
        assert phase and study.io.digest(phase["trace"]) == phase["trace_sha256"]
        if state is not None:
            assert all(phase["trace"][0][key] == state[key] for key in study.base.STATE)
        state = {key: phase["trace"][-1][key] for key in study.base.STATE}
    assert state == report["release"]
    for leg in report["legs"]:
        assert leg["start"] == state
        if state is None:
            assert leg["status"] == "blocked" and leg["run"] is None
            continue
        run = leg["run"]
        assert all(run["trace"][0][key] == state[key] for key in study.base.STATE)
        assert study.io.digest(run["trace"]) == run["trace_sha256"]
        peak = max(abs(tau) for r in run["trace"] if r["command"] for tau in r["command"]["requested_nm"])
        assert peak == run["peak_requested_nm"]
        assert max(s["stress_pa"] for s in run["beam"]) == run["stress_pa"]
        assert max(s["displacement_m"] for s in run["beam"]) == run["displacement_m"]
        passed = (all(run["checks"].values()) and peak <= report["caps"]["requested_torque_nm"]
                  and run["stress_pa"] <= report["caps"]["stress_pa"]
                  and report["identity"]["mass_kg"] <= report["caps"]["mass_kg"])
        state = {k: run["trace"][-1][k] for k in study.base.STATE} if passed else None
        assert state == leg["result"]["handoff"]
    assert (state is not None) == report["route_passed"]
    assert report["route_passed"] is True
    assert all(leg["status"] == "passed" for leg in report["legs"])
