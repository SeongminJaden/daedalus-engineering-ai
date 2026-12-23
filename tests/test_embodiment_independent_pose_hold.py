from pathlib import Path
import json
import numpy as np
from scipy.spatial.transform import Rotation
from core.assembly import forward_kinematics
from projects.manipulator import embodiment_independent_pose_hold as m


def test_archive_shared_targets_and_control_exclusion():
    r=m.study()
    path=Path(__file__).resolve().parents[1]/"docs/physical_ai/embodiment-independent-pose-hold-v1.json"
    assert r==json.loads(path.read_text())
    for tid in {x["pose_target_id"] for x in r["rows"]}:
        pair=[x for x in r["rows"] if x["pose_target_id"]==tid]
        assert len(pair)==2 and pair[0]["goal_m"]==pair[1]["goal_m"]
    outside=[x for x in r["rows"] if x["status"]=="outside_position_reach_bound"]
    assert len(outside)==2 and all(x["full_pose"] is None for x in outside)


def test_forward_verification_from_retargeted_joints():
    r=m.study()
    bc=m.design.prior.clone.bc
    solved=[x for x in r["rows"] if x["status"]=="solved"]
    assert len(solved)==6
    for x in solved:
        arm=bc._changed_forearm_length(bc.build_arm(),x["forearm_change_m"])
        frame=forward_kinematics(arm,x["full_pose"]["q_rad"]).tool
        assert np.linalg.norm(frame[:3,3]-x["goal_m"])<=r["position_tolerance_m"]
        assert Rotation.from_matrix(frame[:3,:3].T@r["orientation_base"]).magnitude()<=r["orientation_tolerance_rad"]
        assert x["position_control_orientation_error_rad"]>r["orientation_tolerance_rad"]
