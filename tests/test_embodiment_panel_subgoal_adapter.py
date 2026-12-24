import hashlib
import json
import math

import numpy as np
import pytest
from core.assembly import forward_kinematics
from projects.manipulator import embodiment_panel_subgoal_adapter as sim


def test_frozen_panel_and_no_inference_when_no_improving_step(monkeypatch):
    monkeypatch.setattr(sim.panel.gate.adapter,"infer",lambda *a,**kw:pytest.fail("Unexpected inference"))
    report=sim.study()
    raw=(json.dumps(report,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    assert hashlib.sha256(raw).hexdigest()=="d7d0afe6ba1a40b5f37233a488275eee1a78d1d4014c42b65b84474c4372d609"
    for c in report["cases"]:
        for row in c["rows"]:
            s=row["supervised"]
            h,=s["history"]
            assert h["direct_gate"]==row["original"]["decision"]
            assert h["subgoal_request"] is None and s["issued"]==0
            assert s["final_q_rad"]==h["q_before"] and s["termination"]=="no_predicted_decrease"
            assert all(math.dist(np.add(h["tool_before_m"],d),row["goal_m"])>=s["final_error_m"]
                       for d in report["training_displacements_m"])


def test_real_gate_and_ik_positive_supervisor_control():
    # A software control, excluded from the panel experiment and its conclusions.
    arm=sim.panel.prior.build_arm()
    q=[0.,-.5,1.,0.,-.5,0.]
    xyz=forward_kinematics(arm,q).tool_position()
    goal=(xyz+[.016,0,0]).tolist()
    s=sim.run(arm,q,goal,sim.actions())
    first=s["history"][0]
    assert first["direct_gate"]["clone_response"] is None
    assert first["subgoal_gate"]["status"]=="issued" and first["status"]=="applied"
    assert s["issued"]>=1 and 0<s["final_error_m"]<.016
    assert s["issued"]<=sim.RULE["max_actions"]
    assert math.dist(forward_kinematics(arm,s["final_q_rad"]).tool_position(),goal)==pytest.approx(s["final_error_m"])


def test_deterministic_tie_break_and_no_motion():
    a=[[.001,.001,0.],[.001,-.001,0.]]
    assert sim.choose([0.,0.,0.],[.003,0.,0.],a)==a[1]
    assert sim.choose([0.,0.,0.],[.003,0.,0.],list(reversed(a)))==a[1]
    assert sim.choose([0.,0.,0.],[.0001,0.,0.],a) is None
