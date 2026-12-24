import hashlib
import json
import math
import numpy as np
import pytest
from core.assembly import forward_kinematics
from projects.manipulator import embodiment_support_informed_stations as sim


def test_predeclared_targets_independent_of_policy_and_solver(monkeypatch):
    def forbidden(*args,**kwargs):
        pytest.fail("Task construction consulted policy or IK outcomes")
    monkeypatch.setattr(sim.gate,"gated_infer",forbidden)
    monkeypatch.setattr(sim.prior,"retarget",forbidden)
    t=sim.station_task()
    a=np.array(t["nominal_anchor_m"])
    c=np.array(t["feature_mean_m"])
    expected=np.array([c,(c+t["first_feature_m"])/2,(c+t["last_feature_m"])/2])+a
    np.testing.assert_array_equal(t["targets_m"],expected)
    assert t["feature_count"]==11 and t["split"]=="development"


def test_identical_goals_only_supported_inference_and_fk(monkeypatch):
    calls=[]
    original=sim.gate.adapter.infer
    def observe(request,**kwargs):
        calls.append(request["request_sha256"])
        return original(request,**kwargs)
    monkeypatch.setattr(sim.gate.adapter,"infer",observe)
    r=sim.study()
    assert r["eligible_designs"]==["nominal"]
    assert [c["issued"] for c in r["cases"]]==[0,3,0]
    assert [c["teacher_goal_passes"] for c in r["cases"]]==[3,3,3]
    assert calls==[s["request"]["request_sha256"] for s in r["cases"][1]["rows"]]
    for c,change in zip(r["cases"],[-.02,0.,.02],strict=True):
        arm=sim.prior._changed_forearm_length(sim.prior.build_arm(),change)
        assert c["seed_q_rad"]==sim.SEED
        for row,ref in zip(c["rows"],r["cases"][1]["rows"],strict=True):
            assert row["pair_id"]==ref["pair_id"] and row["goal_m"]==ref["goal_m"]
            if row["clone"] is None:
                assert row["gate"]["clone_response"] is None
            else:
                q=row["clone"]["q_rad"]
                err=math.dist(forward_kinematics(arm,q).tool_position(),row["goal_m"])
                assert arm.within_limits(q,tol=0.) and err==pytest.approx(row["clone"]["goal_error_m"])
    raw=(json.dumps(r,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    assert hashlib.sha256(raw).hexdigest()=="857536cee822e5ccce260ef62d358721a6526997c6a5508031b9f33cfd1af9ca"


def test_limit_validation_and_reach_failure_retention():
    with pytest.raises(ValueError,match="Counts"):
        sim.study(min_issued=4)
    arm=sim.prior.build_arm()
    goal=[2.,0.,0.]
    negative=sim.prior.retarget(arm,sim.SEED,goal,goal)
    assert negative["status"]=="outside_command_reach_bound" and negative["goal_pass"] is None
