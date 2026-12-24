import hashlib
import json

import numpy as np
import pytest
from core.assembly import forward_kinematics, joint_torques
from physics.dynamics.forward import forward_dynamics
from projects.manipulator import embodiment_clone_gain_quintic as sim


def test_quintic_endpoints_and_interior_inverse_dynamics():
    arm=sim.static.source.panel.prior.build_arm()
    q0=np.array([0.,-.5,1.,0.,-.5,0.])
    q1=q0+np.array([.02,-.01,.03,0.,0.,0.])
    goal=forward_kinematics(arm,q1).tool_position().tolist()
    section=sim.static.beam.section(arm)
    end=sim.static.response(arm,section,{"q_rad":q1.tolist(),"goal_error_m":0.},goal)
    route=sim.trajectory(arm,section,q0,end,goal)
    states=route["samples"]
    assert len(states)==9 and states[-1]["time_s"]==.25
    for s,q in zip([states[0],states[-1]],[q0,q1]):
        np.testing.assert_array_equal(s["q_rad"],q)
        np.testing.assert_array_equal(s["qd_rad_s"],np.zeros(6))
        np.testing.assert_array_equal(s["qdd_rad_s2"],np.zeros(6))
        np.testing.assert_allclose(s["required_nm"],joint_torques(arm,q,2700.),atol=1e-10)
    mid=states[2]
    u=.25
    np.testing.assert_allclose(mid["q_rad"],q0+(q1-q0)*(10*u**3-15*u**4+6*u**5))
    acc=forward_dynamics(arm,mid["q_rad"],mid["qd_rad_s"],mid["required_nm"],2700.)
    np.testing.assert_allclose(acc,mid["qdd_rad_s2"],atol=1e-9)
    assert np.linalg.norm(acc)>1.
    assert all(s["elbow_projection_error_nm"]<1e-8 for s in states)


def test_hash_and_terminal_mismatch(tmp_path):
    bad=tmp_path/"bad.json"
    bad.write_text("{}")
    with pytest.raises(ValueError,match="hash mismatch"):
        sim.study(bad,bad)
    arm=sim.static.source.panel.prior.build_arm()
    with pytest.raises(ValueError,match="joint digest"):
        sim.trajectory(arm,sim.static.beam.section(arm),[0.]*6,{"q_rad":[0.]*6,"q_sha256":"bad"},[0.]*3)


def test_parent_projection_retains_null_paths(tmp_path,monkeypatch):
    def write(p,doc):
        raw=(json.dumps(doc,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
        p.write_bytes(raw)
        return hashlib.sha256(raw).hexdigest()
    policy_path=tmp_path/"policy.json"
    assert write(policy_path,sim.static.source.study())==sim.static.SOURCE_SHA
    base=sim.static.study(policy_path,max_torque_nm=4.,max_stress_pa=100000.,max_tip_m=.5e-6)
    static_path=tmp_path/"static.json"
    assert write(static_path,base)==sim.STATIC_SHA
    # Fast roster regression; the numeric test above separately exercises the full motion evaluator.
    calls=[]
    def stub(arm,section,seed,end,goal):
        calls.append(end["q_sha256"])
        return dict(terminal_error_m=end["goal_error_m"],**dict.fromkeys(sim.METRICS,0.))
    monkeypatch.setattr(sim,"trajectory",stub)
    result=sim.study(static_path,policy_path)
    assert len(calls)==57 and len(result["options"])==36
    assert sum(r["motion"] is None for o in result["options"] for r in o["rows"])==60
