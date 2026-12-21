import json

import numpy as np
import pytest
from projects.manipulator import embodiment_behavior_clone_base_replay as m


def test_independent_correction_and_aligned_forward_inverse():
    _,_,pair,_,_,arm,_ = m.source.matched.inputs()
    link = arm.link("base_column")
    old = m.source.properties(link,np.eye(3))
    new = m.source.properties(link,m.source.ALIGN)
    delta = m.yaw_delta(link,m.source.DENSITY)
    v = np.array([.2,-.1,.3,.2,-.4,.1])
    a = np.array([1.,.2,.3,-.4,.5,-.1])
    expected = np.zeros((6,6))
    expected[0,0] = delta
    for offset in (0.,1.2):
        q = np.array(pair["policies"]["learned"]["knots"][0]["q_rad"])
        q[0] += offset
        np.testing.assert_allclose(m.source.joint_inertia(arm,q,new)-m.source.joint_inertia(arm,q,old),expected,atol=1e-14)
        tau = m.torque(arm,q,v,a,None,delta=delta)
        np.testing.assert_allclose(m.acceleration(arm,q,v,tau,m.source.DENSITY,delta=delta),a,atol=1e-11)
        np.testing.assert_allclose(tau-m.fb.requested_torque(arm,q,v,a),expected@a,atol=1e-14)


def test_frozen_controls_and_translated_score():
    doc = json.loads((m.fb.bc.ROOT/"embodiment-behavior-clone-base-replay-v1.json").read_text())
    m.fb.bc.verify(doc)
    control = m.fb.dynamics.load(m.clean.CONTROL,m.clean.CONTROL_SHA)
    assert doc["cases"]["original_control"] == control["cases"]["learned"]["runs"]
    for label in ("aligned_matched","aligned_stale"):
        for row in doc["cases"][label]:
            assert row["checks"]["completed"]
            assert row["passes"] == all(row["checks"].values())
            assert row["endpoint_goal_error_m"] == pytest.approx(row["world_endpoint"]["translated_goal_error_m"],abs=1e-14)
            assert row["world_endpoint"]["fixed_goal_error_m"] > .048
        assert doc["comparisons"][label]["within_2um"]
    assert doc["cases"]["aligned_matched"] != doc["cases"]["aligned_stale"]


def test_requested_model_and_hold_are_used_at_both_midpoint_stages():
    _,_,pair,goal,_,arm,_ = m.source.matched.inputs()
    knots = np.array([k["q_rad"] for k in pair["policies"]["learned"]["knots"]])
    requests, stages = [], []
    def request(model,q,v,a,gravity_model):
        requests.append(q.copy())
        return np.zeros_like(q)+11.
    def solve(model,q,v,tau,density):
        stages.append(tau.copy())
        return np.zeros_like(q)
    row = m.fb.simulate(arm,knots,goal,4,integrator="explicit_midpoint",
                        plant_acceleration=solve,controller_torque=request)
    assert len(requests) == row["clipped_updates"] == 72
    assert len(stages) == 72*4*2
    assert np.all(np.asarray(stages)==10.)
