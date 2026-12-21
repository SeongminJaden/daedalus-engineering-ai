import json

import pytest
from projects.manipulator import embodiment_behavior_clone_fixed_pose_replay as m


def test_missing_endpoint_does_not_create_delta():
    a = dict.fromkeys(m.FIELDS,0.)
    b = dict(a,fixed_goal_error_m=None)
    assert m.difference(a,b)["fixed_goal_error_m"] is None


def test_archive_controls_and_independent_knot_scores():
    doc = json.loads((m.fb.bc.ROOT/"embodiment-behavior-clone-fixed-pose-replay-v1.json").read_text())
    m.fb.bc.verify(doc)
    source = m.fb.dynamics.load(m.SOURCE,m.SOURCE_SHA)
    old = m.fb.dynamics.load(m.CONTROL,m.CONTROL_SHA)
    _,_,_,goal,_,arm,_ = m.model.source.matched.inputs()
    for hz,pair in doc["rates_hz"].items():
        full,pos = pair["full_pose"],pair["position_only"]
        assert pos == old["rates_hz"][hz]["retargeted"]
        assert pair["full_minus_position_only"] == m.difference(full,pos)
        assert full["passes"] == all(full["checks"].values())
        assert full["checks"]["completed"] and len(full["control_tick_q_rad"])==73
        final = m.forward_kinematics(arm,full["control_tick_q_rad"][-1]).tool
        assert m.np.linalg.norm(final[:3,3]+m.replay.previous.SHIFT-goal)==pytest.approx(full["fixed_goal_error_m"])
        r = m.np.array(source["pose_knots"][-1]["world_rotation"])
        assert m.Rotation.from_matrix(r@final[:3,:3].T).magnitude()==pytest.approx(full["final_angle_vs_original_reference_rad"])
        assert full["final_angle_vs_original_reference_rad"] < pos["final_angle_vs_original_reference_rad"]
        assert full["clipped_updates"]==0
