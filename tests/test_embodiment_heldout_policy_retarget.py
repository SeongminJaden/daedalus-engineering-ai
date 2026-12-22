import copy
import json
import math
import pytest
from core.assembly import forward_kinematics
from projects.manipulator import embodiment_heldout_policy_retarget as study


def test_lineage_rejects_relabelled_training_or_development_copy():
    demo,_=study.frozen.load_demo(study.bc.ROOT/"embodiment-demo-v1.json","held_out")
    dev,_=study.frozen.load_demo(study.bc.ROOT/"embodiment-demo-development-v1.json","development")
    train=study.frozen.load(study.bc.TRAIN,study.TRAIN_FILE)
    ckpt=study.frozen.load(study.bc.CHECKPOINT,study.frozen.CHECKPOINT_FILE)
    study.validate_split(demo,dev,train,ckpt)
    with pytest.raises(ValueError):
        study.validate_split(demo,{**dev,"samples":demo["samples"]},train,ckpt)
    edited=copy.deepcopy(train)
    edited["episodes"][0]["task"]["xyz_m"]=[s["xyz"] for s in demo["samples"]]
    with pytest.raises(ValueError):
        study.validate_split(demo,dev,edited,ckpt)


def test_exact_archive_and_static_failure_seeds():
    result=study.study()
    assert result==json.loads((study.bc.ROOT/"embodiment-heldout-policy-retarget-v1.json").read_text())
    assert result["split"]=="held_out"
    assert result["trajectory_group_id"]=="4a46fcd7811d5cd1bb3713dcec85921c2a3c6248022c370d756cc03db13c442c"
    for case in result["cases"]:
        arm=study.bc._changed_forearm_length(study.bc.build_arm(),case["forearm_change_m"])
        for p in case["policies"].values():
            seed=list(study.bc.SEED)
            assert p["passing_sites"]==(3 if case["forearm_change_m"]>0 else 2)
            for r in p["samples"]:
                s=r["ik"]
                assert r["seed_q_rad"]==seed
                assert math.dist(forward_kinematics(arm,s["retarget_q_rad"]).tool_position(),r["goal_m"])==r["goal_error_m"]
                assert s["within_joint_limits"] and s["torque_passes"]
                if s["success"]:
                    seed=s["retarget_q_rad"]
                else:
                    assert s["position_status"]=="outside_reach_bound"
                    assert s["outer_reach_excess_m"]>s["position_tolerance_m"]
            assert p["final_accepted_q_rad"]==seed
