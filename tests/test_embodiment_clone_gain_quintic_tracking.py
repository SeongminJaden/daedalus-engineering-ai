import math
import numpy as np
import pytest
from core.assembly import forward_kinematics
from physics.dynamics.equations import inverse_dynamics
from physics.dynamics.forward import forward_dynamics
from projects.manipulator import embodiment_clone_gain_quintic_tracking as sim


def fixture():
    arm=sim.prior.static.source.panel.prior.build_arm()
    q0=np.array([0.,-.4,.8,0.,-.4,0.])
    q1=q0+np.array([.01,.02,-.01,0.,0.,0.])
    refs=[]
    for i in range(9):
        q,v,a=sim.prior.state(q0,q1,i/8,.25)
        refs.append(dict(time_s=i/32,q_rad=q.tolist(),qd_rad_s=v.tolist(),qdd_rad_s2=a.tolist()))
    goal=forward_kinematics(arm,q1).tool_position()
    return arm,dict(samples=refs,seed_q_rad=q0.tolist()),goal


def test_feedback_and_first_interval_independent():
    arm,motion,goal=fixture()
    run=sim.replay(arm,motion,goal,cap=1.)
    assert run["completed"] and run["clipped_commands"]>0
    assert run["trace"][0]["q_rad"]==motion["seed_q_rad"]
    q=np.array(motion["seed_q_rad"])
    v=np.zeros(6)
    tau=np.clip(inverse_dynamics(arm,q,v,np.zeros(6),2700.),-1,1)
    h=1/256
    for _ in range(8):
        a=forward_dynamics(arm,q,v,tau,2700.)
        vm=v+.5*h*a
        am=forward_dynamics(arm,q+.5*h*v,vm,tau,2700.)
        q,v=q+h*vm,v+h*am
    second=run["trace"][1]
    np.testing.assert_allclose(q,second["q_rad"],rtol=0,atol=1e-12)
    ref=motion["samples"][1]
    demand=np.array(ref["qdd_rad_s2"])+36*(ref["q_rad"]-q)+12*(ref["qd_rad_s"]-v)
    np.testing.assert_allclose(second["command"]["requested_nm"],inverse_dynamics(arm,q,v,demand,2700.))
    assert run["trace"][-1]["command"] is None
    assert math.dist(run["trace"][-1]["tcp_m"],goal)==pytest.approx(run["terminal_task_error_m"])


def test_stop_withholds_terminal_and_clock_mismatch(monkeypatch):
    arm,motion,goal=fixture()
    monkeypatch.setattr(sim.servo,"midpoint_step",lambda *args:(np.full(6,20.),np.zeros(6)))
    run=sim.replay(arm,motion,goal,3.)
    assert run["stop"]==dict(reason="nonfinite_or_joint_travel",tick=0,substep=1)
    assert not run["completed"] and run["goal_pass"] is None and run["terminal_task_error_m"] is None
    motion["samples"][1]["time_s"]+=.01
    with pytest.raises(ValueError,match="clock"):
        sim.replay(arm,motion,goal,3.)


def test_input_tamper_refused(tmp_path):
    p=tmp_path/"source.json"
    p.write_text("{}")
    with pytest.raises(ValueError,match="hash mismatch"):
        sim.study(p)


def test_missing_commands_never_enter_replay(tmp_path,monkeypatch):
    import hashlib
    import json
    arm,motion,goal=fixture()
    digest=sim.prior.static.source.panel.prior._digest
    motion["terminal_error_m"]=0.
    valid=dict(goal_m=goal.tolist(),source_row_id="r1",request_sha256="request",source_status="converged",motion=motion)
    missing=dict(valid,source_status="abstained",motion=None)
    common=dict(group="support_informed",anchor="long",design="nominal",design_sha256=digest(arm.model_dump(mode="json")))
    parent=dict(policy_source_sha256="policy",adapter_sha256="adapter",checkpoint_sha256="checkpoint",split="development",
                options=[dict(common,method="frozen",rows=[missing]),dict(common,method="teacher",rows=[valid])])
    raw=json.dumps(parent).encode()
    path=tmp_path/"fixture.json"
    path.write_bytes(raw)
    monkeypatch.setattr(sim,"SOURCE_SHA",hashlib.sha256(raw).hexdigest())
    calls=[]
    monkeypatch.setattr(sim,"replay",lambda arm,motion,goal,cap:calls.append(cap))
    d=sim.study(path)
    assert calls==[4.,3.] and d["cases"][0]["results"] is None and d["cases"][0]["source_status"]=="abstained"
