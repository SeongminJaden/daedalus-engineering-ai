import hashlib
import json
import math

import numpy as np
import pytest
from core.assembly import forward_kinematics
from projects.manipulator import embodiment_common_seed_clone_targets as study


def test_all_paired_requests_abstain_without_inference(monkeypatch):
    monkeypatch.setattr(study.gate.adapter,"infer",lambda *args,**kwargs: pytest.fail("Unsupported inference"))
    report = study.study()
    raw = (json.dumps(report,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    assert hashlib.sha256(raw).hexdigest()=="694fdfda40c381d1b1f52d178c2e2b8e0b272f041d962c9ec0b947e116e9bbaa"
    rows=report["rows"]
    assert len(rows)==len({r["row_id"] for r in rows})==9
    assert len({r["pair_id"] for r in rows})==3
    for r in rows:
        assert r["gate"]["max_signed_facet_distance_m"]>study.gate.EPS_M
        assert r["gate"]["clone_response"] is None and r["clone"] is None
        assert r["request"]["goal_xyz"]==r["goal_m"]
        assert r["seed_q_rad"]==study.TASK["seed_q_rad"]


def test_teacher_goals_reach_and_fk():
    rows=study.study()["rows"]
    for i,(change,n) in enumerate([(-.02,1),(0.,2),(.02,3)]):
        arm=study._changed_forearm_length(study.build_arm(),change)
        group=rows[3*i:3*i+3]
        assert sum(r["teacher"]["goal_pass"] is True for r in group)==n
        for r in group:
            t=r["teacher"]
            np.testing.assert_allclose(r["teacher_command_m"],r["goal_m"],rtol=0,atol=1e-15)
            if t["q_rad"] is None:
                assert t["status"]=="outside_command_reach_bound" and t["outer_excess_m"]>.001
            else:
                xyz=forward_kinematics(arm,t["q_rad"]).tool_position()
                assert math.dist(xyz,r["goal_m"])==pytest.approx(t["goal_error_m"],abs=1e-13)


def test_gate_positive_control_uses_unchanged_clone_and_same_ik():
    # An isolated training-domain control, deliberately excluded from the independent task.
    adapter=study.gate.adapter
    data=json.loads((study.gate.data/adapter.bc.TRAIN).read_bytes())
    delta=np.mean([np.subtract(s["goal_xyz"],s["tool_xyz"]) for ep in data["episodes"] for s in ep["samples"]],axis=0)
    arm=study.build_arm()
    seed=[0.,.3,.7,0.,-.4,0.]
    tool=forward_kinematics(arm,seed).tool_position()
    goal=(tool+delta).tolist()
    request=adapter.make_request(tool.tolist(),goal)
    decision=study.gate.gated_infer(request)
    assert decision["status"]=="issued" and decision["clone_response"]==adapter.infer(request)
    result=study.retarget(arm,seed,decision["clone_response"]["command_target_xyz_m"],goal)
    assert result["status"]=="converged"
