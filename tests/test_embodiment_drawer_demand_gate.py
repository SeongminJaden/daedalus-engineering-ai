import json
import math
import os
from pathlib import Path

import numpy as np
import pytest
from core.assembly import joint_torques, forward_kinematics, gravity_vector


@pytest.fixture(scope="module")
def study():
    from projects.manipulator import embodiment_drawer_demand_gate
    return embodiment_drawer_demand_gate


@pytest.fixture(scope="module")
def report(study):
    path = os.getenv("DRAWER_GATE_REPORT")
    return json.loads(Path(path).read_text()) if path else study.audit()


def test_forecast_witness_at_stationary_start(study, report):
    donor = study.io.pinned(study.source.NOMINAL)
    bc, geo = study.sim.source.radial.bc, study.sim.source.transfer.wall
    arm = geo.section_arm(bc._changed_forearm_length(bc.build_arm(),-.02),tuple(donor["section_mm"]))
    q = np.asarray(report["release"]["reference_q_rad"])
    h = 1e-5
    def tcp(v):
        return forward_kinematics(arm,v).tool_position()
    jac = np.column_stack([(tcp(q+h*e)-tcp(q-h*e))/(2*h) for e in np.eye(6)])
    demand = joint_torques(arm,q,2700.) - jac.T@(report["protocol"]["payload_kg"]*gravity_vector())
    predictions = [t["screen"] for t in report["trials"] if t["screen"]]
    if not predictions:
        predictions = [study.screen(arm,donor["release"],q.tolist(),donor)]
    for forecast in predictions:
        assert len(forecast["samples"]) == 33
        assert math.isclose(forecast["samples"][0]["torque_nm"],max(abs(demand)),abs_tol=1e-8)
        for key,i in forecast["governing"].items():
            assert forecast["samples"][i][key] == max(r[key] for r in forecast["samples"])


def test_paired_counterfactuals_and_full_denominator(study, report):
    p = report["protocol"]
    assert p["goals_m"] == [[.465,.222,.065],[.479,.222,.065]]
    assert report["protocol_sha256"] == study.io.digest(p)
    assert len(report["trials"]) == 2
    for trial,spacing in zip(report["trials"],report["goal_spacing"],strict=True):
        assert trial["goal_m"] == spacing["goal_m"]
        if trial["screen"] is None:
            assert trial["baseline_run"] is None and trial["classification"] is None
            continue
        prediction = trial["screen"]
        run = trial["baseline_run"]
        assert spacing["historical_gap_m"] >= .020 and trial["delta_gap_m"] >= .004
        assert run["trace_sha256"] == study.io.digest(run["trace"])
        assert all(run["trace"][0][k] == v for k,v in report["release"].items())
        assert prediction["allow"] == all(m >= 0 for m in prediction["margins"].values())
        assert trial["gated_status"] == (trial["baseline_status"] if prediction["allow"] else "withheld")
        assert trial["baseline_result"]["status"] == trial["baseline_status"]
