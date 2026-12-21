import json
import math

import numpy as np
import pytest

from core.assembly import joint_torques
from projects.manipulator import embodiment_behavior_clone_dynamics as m


def test_quintic_end_conditions_and_exact_extrema():
    a=np.array([.2,-.4])
    b=np.array([-.1,.4])
    dt=.5
    for u,q in [(0,a),(1,b)]:
        pos,vel,acc=m.quintic(a,b,u,dt)
        np.testing.assert_allclose(pos,q)
        np.testing.assert_array_equal(vel,[0,0])
        np.testing.assert_array_equal(acc,[0,0])
    assert np.max(abs(m.quintic(a,b,.5,dt)[1])) == pytest.approx(.8*1.875/dt)
    for u in [(3-math.sqrt(3))/6,(3+math.sqrt(3))/6]:
        assert np.max(abs(m.quintic(a,b,u,dt)[2])) == pytest.approx(.8*10/math.sqrt(3)/dt**2)


def test_static_limit_failure_and_trajectory_identity():
    src = m.load(m.SOURCE,m.SOURCE_SHA)
    pair = src["pairs"][0]
    arm = m.bc._changed_forearm_length(m.bc.build_arm(),pair["forearm_change_m"])
    trial = pair["policies"]["teacher"]
    q = trial["knots"][0]["q_rad"]
    for knot in trial["knots"]:
        knot["q_rad"] = q
    with pytest.raises(ValueError,match="trajectory changed"):
        m.assess(arm,pair,"teacher")
    trial["trajectory_sha256"] = m.bc._digest([pair["design_sha256"],pair["task_id"],"teacher",trial["knots"]])
    result = m.assess(arm,pair,"teacher")
    np.testing.assert_allclose([r["signed_peak_torque_nm"] for r in result["joints"]],joint_torques(arm,q,2700.),atol=1e-12)
    trial["passes"]=False
    assert m.assess(arm,pair,"teacher")["status"] == "upstream_failure"


def test_all_eight_paired_trajectories():
    stored=json.loads((m.bc.ROOT/"embodiment-behavior-clone-dynamics-v1.json").read_text())
    result=m.study()
    assert len(result["pairs"])==4
    for p,ref in zip(result["pairs"],stored["pairs"],strict=True):
        assert p["pair_id"]==ref["pair_id"]
        for name in ("learned","teacher"):
            t=p["policies"][name]
            assert t["status"]=="pass" and t["samples"]==73 and len(t["joints"])==6
            assert t["minimum_torque_margin_nm"]==pytest.approx(ref["policies"][name]["minimum_torque_margin_nm"],abs=1e-10)
