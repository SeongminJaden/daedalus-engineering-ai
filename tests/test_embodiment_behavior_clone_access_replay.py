import json

import numpy as np
import pytest
from projects.manipulator import embodiment_behavior_clone_access_replay as m


def test_phase_propagates_initial_velocity_across_boundary(monkeypatch):
    _,_,pair,_,_,arm,_=m.model.source.matched.inputs()
    q=np.array(pair["policies"]["learned"]["knots"][0]["q_rad"])
    v=np.linspace(.01,.06,6)
    observed=[]
    def command(arm,q,v,a,gravity_model,delta):
        observed.append(v.copy())
        return np.zeros_like(v)
    monkeypatch.setattr(m.model,"torque",command)
    monkeypatch.setattr(m.model,"acceleration",lambda arm,q,v,t,density,delta: np.zeros_like(v))
    ref=[(q,np.zeros(6),np.zeros(6))]*2
    first,_,_,_=m.phase(arm,(q,v),ref,4,0.)
    second,states,_,_=m.phase(arm,first,ref,4,0.)
    np.testing.assert_allclose(states[0],q+v/m.fb.HZ)
    np.testing.assert_allclose(second[0],q+2*v/m.fb.HZ)
    np.testing.assert_array_equal(observed,[v,v])


def test_archive_chained_vs_ideal():
    doc=json.loads((m.fb.bc.ROOT/"embodiment-behavior-clone-access-replay-v1.json").read_text())
    m.fb.bc.verify(doc)
    base=m.fb.dynamics.load(m.clearance.SOURCE,m.clearance.SOURCE_SHA)
    for hz,run in doc["rates_hz"].items():
        a,t=run["approach"],run["task"]
        assert a["termination"]=="complete" and a["sample_count"]==97
        assert run["handoff"]["max_joint_speed_rad_s"]>0
        assert t["termination"]=="complete" and t["sample_count"]==73
        assert t["passes"]==all(t["checks"].values())
        assert t["minus_ideal_start"]==m.prior.difference(t,base["rates_hz"][hz]["full_pose"])
        assert t["fixed_goal_error_m"]==pytest.approx(t["knot_errors"][-1]["task_error_m"])
