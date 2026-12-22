import json
import numpy as np
from core.assembly import forward_kinematics
from projects.manipulator import embodiment_development_policy_budget as study


def test_archive_reproduction_and_unused_second_calls():
    result = study.study()
    assert result == json.loads((study.bc.ROOT/"embodiment-development-policy-budget-v1.json").read_text())
    assert len(result["cases"]) == 3 and result["split"] == "development"
    for c in result["cases"]:
        for policy in c["policies"].values():
            assert policy["one"] == policy["two"]
            assert policy["one"]["calls_used"] == policy["one"]["passed_sites"] == 3
            assert policy["one"]["corrections_used"] == 0


def test_second_call_uses_achieved_pose_and_hard_failures_stop():
    arm = study.bc.build_arm()
    q = study.bc.SEED
    start = forward_kinematics(arm,q).tool_position()
    goal = (start+[-.015,.005,0]).tolist()
    samples = [dict(t=0.,xyz=start.tolist()),dict(t=.35,xyz=goal)]
    partial = study.replay(arm,q,samples,np.eye(3)*.8,2)
    first,second = partial["sites"][0]["calls"]
    assert first["goal_error_m"] > study.GOAL_TOL
    assert second["observed_tool_m"] == first["achieved_tool_m"]
    assert partial["passed_sites"] == partial["corrections_used"] == 1
    blocked = study.replay(arm,q,[samples[0],dict(t=.1,xyz=[9.,9.,9.]),samples[1]],np.eye(3),2)
    assert blocked["calls_used"] == 1
    assert [s["status"] for s in blocked["sites"]] == ["ik_travel_or_torque_failure","unassessed_after_failure"]
    assert blocked["sites"][-1]["final_error_m"] is None
