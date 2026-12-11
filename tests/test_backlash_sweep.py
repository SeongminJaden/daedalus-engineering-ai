"""Joint flank combinations and a separate bound for interior offsets."""
import math

import pytest

from core.assembly.frames import transform_point
from core.assembly.kinematics import forward_kinematics
from projects.manipulator.arm import build_arm
from projects.manipulator.backlash_sweep import backlash_sweep


def test_individual_pass_combined_failure_and_analytical_planar_corner():
    r = backlash_sweep([("j2_shoulder",.002),("j3_elbow",.002)], .0007)
    assert r["verdict"] == "observed_exceedance" and r["evaluated_corners"] == 8
    assert all(row["passes"] for row in r["individual_joints"].values())
    arm = build_arm()
    elbow = forward_kinematics(arm,[0]*6).joint_origins["j3_elbow"][0]
    # Straight chain: shoulder rotates first span by a, distal span by 2a.
    a = .001
    x = elbow*math.cos(a) + (.6-elbow)*math.cos(2*a)
    y = elbow*math.sin(a) + (.6-elbow)*math.sin(2*a)
    expected = math.hypot(x-.6,y)
    assert r["observed_corner_max"]["error_m"] == pytest.approx(expected,abs=1e-14)
    assert r["observed_corner_max"]["pose"] == "extended"
    assert expected <= r["continuous_play_upper_bound"]["error_m"]


def test_corner_max_can_miss_interior_and_returns_inconclusive():
    poses = {"straight":[0]*6}
    r = backlash_sweep([("j2_shoulder",math.tau),("j3_elbow",math.tau)], .7, waypoints=poses)
    assert r["observed_corner_max"]["error_m"] < .7 < r["continuous_play_upper_bound"]["error_m"]
    assert r["verdict"] == "inconclusive"
    arm = build_arm()
    center = forward_kinematics(arm,[0]*6).tool_position()
    moved = forward_kinematics(arm,[0,math.pi,0,0,0,0]).tool_position()
    assert math.dist(center,moved) == pytest.approx(1.2)


def test_three_joint_eccentric_tcp_and_certified_sampled_pose_bound():
    inputs = [("j5_wrist_pitch",.2),("j2_shoulder",.7),("j4_wrist_roll",.3)]
    poses = {"start":[0]*6,"end":[.1,.4,1.1,.3,-.2,.5]}
    tcp = [.04,-.02,.07]
    r = backlash_sweep(inputs,1.,tcp_m=tcp,waypoints=poses,interior_samples=1)
    assert r["pose_count"] == 3 and r["evaluated_corners"] == 24
    assert r["verdict"] == "bounded_within_limit"
    arm = build_arm()
    q = poses["end"]
    origin = transform_point(forward_kinematics(arm,q).tool,tcp)
    for a,b,c in [(0,.17,-.1),(.07,-.31,.12),(-.09,.19,.05)]:
        offset = q.copy()
        offset[4] += a
        offset[1] += b
        offset[3] += c
        point = transform_point(forward_kinematics(arm,offset).tool,tcp)
        assert math.dist(origin,point) <= r["continuous_play_upper_bound"]["error_m"]
    assert backlash_sweep([("j6_tool_roll",0)],0.,waypoints={"q":q})["evaluated_corners"] == 1


@pytest.mark.parametrize("rows", [[], [("j2_shoulder",.1)]*2, [("bad",1)], [("j6_tool_roll",float("nan"))],
                                 [("j6_tool_roll",-.1)], [("j6_tool_roll",.1)]*4])
def test_invalid_joint_spans(rows):
    with pytest.raises(ValueError):
        backlash_sweep(rows,.1)
