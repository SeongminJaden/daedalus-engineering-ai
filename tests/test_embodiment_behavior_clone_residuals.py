import json
import math

from core.assembly import forward_kinematics
from projects.manipulator import embodiment_behavior_clone_residuals as m


def test_export_replays_kinematics_and_signed_closure():
    result = m.study()
    assert result == json.loads((m.bc.ROOT / "embodiment-behavior-clone-residuals-v1.json").read_text())
    assert len(result["pairs"]) == 4
    for pair in result["pairs"]:
        arm = m.bc._changed_forearm_length(m.bc.build_arm(),pair["forearm_change_m"])
        assert len(pair["joint_names"]) == len(set(pair["joint_names"])) == 6
        a, b = pair["policies"].values()
        assert a["knots"][0] == b["knots"][0]
        for policy in (a,b):
            assert [k["time_s"] for k in policy["knots"]] == [0,.5,1,1.5]
            for i, move in enumerate(policy["moves"]):
                for knot, vector in [(i,"tool_before_m"),(i+1,"achieved_m")]:
                    q = policy["knots"][knot]["q_rad"]
                    assert math.dist(forward_kinematics(arm,q).tool_position(),move[vector]) < 1e-12
                predicted = [u-v for u,v in zip(move["command_m"],move["goal_m"])]
                assert math.dist(predicted,move["prediction_error_m"]) < 1e-15
                assert math.dist([u+v for u,v in zip(predicted,move["ik_residual_m"])],move["goal_error_m"]) < 1e-15
    assert result["summary"]["teacher"]["rms_um"]["prediction_error"] == 0
    assert result["summary"]["learned"]["rms_um"]["prediction_error"] > 18


def test_failed_initialization_has_no_fabricated_knots():
    row = dict(start_pass=False, design_sha256="design", policies={"teacher":dict(matched_transitions=None, success=False)})
    result = m.trajectory(None,{"task_id":"unreachable"},row,"teacher",None)
    assert result["knots"] == result["moves"] == [] and not result["passes"]
