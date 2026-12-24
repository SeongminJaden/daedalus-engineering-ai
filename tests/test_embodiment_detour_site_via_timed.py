import hashlib
import json
import math
import numpy as np
import pytest
from core.assembly import forward_kinematics,gravity_vector,joint_torques
from projects.manipulator import embodiment_detour_site_via_timed as study


def test_paired_clocks_and_control_lineage():
    src=json.loads(study.SOURCE.read_bytes())
    assert hashlib.sha256(study.SOURCE.read_bytes()).hexdigest()==study.SHA
    r=json.loads(study.ARCHIVE.read_bytes())
    direct,fold=r["runs"]
    assert r["design_sha256"]==src["design_sha256"] and r["payload_kg"]==.125
    assert r["periods"]==[24,40] and r["deadline_s"]==2.
    assert r["start_qd_rad_s"]==[0.]*6
    assert direct["knots"][::2]==fold["knots"][::2]==[src["start_q_rad"],src["end_q_rad"]]
    np.testing.assert_allclose(np.subtract(fold["knots"][1],direct["knots"][1]),[0,0,0,0,-1,0],atol=1e-15)
    assert direct["static_pass"] is False and fold["static_pass"] is True
    for case in r["runs"]:
        tr=case["run"]["trace"]
        assert [s["time_s"] for s in tr]==[i/32 for i in range(len(tr))]
        assert tr[0]["reference_q_rad"]==tr[0]["q_rad"]==case["knots"][0]
        if len(tr)>24:
            assert tr[24]["reference_q_rad"]==case["knots"][1]
        if case["run"]["completed"]:
            assert len(tr)==65 and tr[-1]["reference_q_rad"]==case["knots"][-1]
        assert len(case["stock"])==len(tr) and all(len(t["pairs"])==10 for t in case["stock"])


def test_achieved_errors_first_command_and_beam_witness():
    short=study.via.direct.postures.sites.short
    arm,*_=short.sources()
    beam=short.loaded.replay.SCHEDULE.parent.beam.beam
    elbow=next(i for i,j in enumerate(arm.actuated_joints()) if j.child=="forearm")
    r=json.loads(study.ARCHIVE.read_bytes())
    for case in r["runs"]:
        trace=case["run"]["trace"]
        for row in trace:
            assert row["task_error_m"]==pytest.approx(math.dist(forward_kinematics(arm,row["q_rad"]).tool_position(),r["goal_m"]),abs=1e-14)
        tau=joint_torques(arm,trace[0]["q_rad"],2700.,tip_force_n=.125*gravity_vector())
        np.testing.assert_allclose(tau,trace[0]["command"]["requested_nm"],atol=1e-10)
        w=case["beam"]["peaks"]["stress_pa"]
        q,v=map(np.asarray,(trace[w["tick"]]["q_rad"],trace[w["tick"]]["qd_rad_s"]))
        tau=np.asarray(trace[w["tick"]-int(w["side"]=="left")]["command"]["applied_nm"])
        a=short.loaded.solve(arm,q,v,tau,2700.)
        demand=beam.response(arm,beam.section(arm),(q,v,a),.125,tau,elbow)
        assert demand["peak_stress_pa"]==pytest.approx(w["stress_pa"],abs=1e-8)
        cmds=[row["command"] for row in trace if row["command"]]
        assert sum(bool(c["clipped_joints"]) for c in cmds)==case["metrics"]["clips"]
        assert all(np.max(np.abs(c["applied_nm"]))<=4 for c in cmds)
        assert case["passes"]==all(v is True for v in case["checks"].values())
