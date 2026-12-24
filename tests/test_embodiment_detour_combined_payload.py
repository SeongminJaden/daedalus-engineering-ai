import hashlib
import json
import numpy as np
import pytest
from core.assembly import forward_kinematics, gravity_vector
from projects.manipulator import embodiment_detour_combined_payload as study

ARCHIVE = study.SOURCE.with_name("embodiment-detour-combined-payload-v1.json")


def test_source_identity_references_and_phase_continuity():
    raw = study.SOURCE.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == study.SHA
    source, result = json.loads(raw), json.loads(ARCHIVE.read_bytes())
    for key in ("design_sha256","reference_sha256","policy_sha256","protocol","goals_m","periods","deadlines_s"):
        assert source[key] == result[key]
    assert result["source_sha256"] == study.SHA
    assert result["payload_kg"] == .125 and result["tcp_offset_m"] == [0.]*3
    assert result["design_sha256"] == study.digest(study.assembly().model_dump(mode="json"))
    assert result["zero_phase_metrics"] == [s["metrics"] for s in source["stages"]]
    previous = None
    for s,z in zip(result["stages"],source["stages"]):
        trace = s["run"]["trace"]
        for r,c in zip(trace,z["run"]["trace"],strict=True):
            assert r["time_s"] == c["time_s"] and r["reference_q_rad"] == c["reference_q_rad"]
        start = previous or z["run"]["trace"][0]
        assert all(trace[0][k] == start[k] for k in ("q_rad","qd_rad_s"))
        previous = trace[-1]


def test_gravity_increment_first_command_and_loaded_beam_witness():
    r,z = json.loads(ARCHIVE.read_bytes()),json.loads(study.SOURCE.read_bytes())
    arm = study.assembly()
    s = r["stages"][0]
    trace = s["run"]["trace"]
    q = np.array(trace[0]["q_rad"])
    assert trace[0]["qd_rad_s"] == [0.]*6
    def position(q):
        return forward_kinematics(arm,q).tool_position()
    h = 1e-5
    jac = np.column_stack([(position(q+h*e)-position(q-h*e))/(2*h) for e in np.eye(6)])
    delta = np.array(trace[0]["command"]["requested_nm"])-z["stages"][0]["run"]["trace"][0]["command"]["requested_nm"]
    np.testing.assert_allclose(delta,-jac.T @ gravity_vector()*.125,atol=1e-9)
    w = s["metrics"]["peaks"]["stress_pa"]
    i = w["tick"]
    q,v = map(np.array,(trace[i]["q_rad"],trace[i]["qd_rad_s"]))
    tau = np.array(trace[i-(w["side"]=="left")]["command"]["applied_nm"])
    a = study.solve(arm,q,v,tau,2700.)
    np.testing.assert_allclose(study.payload.torque(arm,q,v,a,.125),tau,atol=1e-9)
    beam = study.replay.SCHEDULE.parent.beam.beam
    elbow = next(i for i,j in enumerate(arm.actuated_joints()) if j.child=="forearm")
    response = beam.response(arm,beam.section(arm),(q,v,a),.125,tau,elbow)
    assert response["peak_stress_pa"] == pytest.approx(w["stress_pa"],abs=1e-8)
    assert response["tip_displacement_m"] == pytest.approx(w["displacement_m"],abs=1e-15)


def test_gate_and_sampled_outcomes():
    r = json.loads(ARCHIVE.read_bytes())
    assert r["zero_eligible"] and not r["route_eligible"]
    assert r["second_leg_status"] == "executed" and all(r["release_checks"].values())
    assert [s["stage"] for s in r["stages"]] == ["first","hold","second"]
    assert [s["metrics"]["clips"] for s in r["stages"]] == [11,0,0]
    assert [s["metrics"]["checks"]["stress_pa"] for s in r["stages"]] == [False,True,False]
    assert [s["metrics"]["checks"]["displacement_m"] for s in r["stages"]] == [False,True,True]
    for s in r["stages"]:
        cmds = [t["command"] for t in s["run"]["trace"] if t["command"]]
        assert s["metrics"]["clips"] == sum(bool(c["clipped_joints"]) for c in cmds)
        assert all(max(abs(x) for x in c["applied_nm"]) <= 4 for c in cmds)
        assert all(len(p["pairs"])==10 for p in s["stock"])
        assert len(s["beam"]["samples"]) == 2*len(cmds)
        assert max(x["projection_error_nm"] for x in s["beam"]["samples"]) < 1e-8
