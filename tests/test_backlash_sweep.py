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


def test_subdivision_finds_actual_interior_exceedance_about_original_tcp():
    joints = [("j2_shoulder",math.tau),("j3_elbow",math.tau)]
    base = backlash_sweep(joints,.7)
    r = backlash_sweep(joints,.7,max_splits=1)
    assert base["verdict"] == "inconclusive" and "subdivision" not in base
    assert r["verdict"] == "observed_exceedance" and r["observed_corner_max"] == base["observed_corner_max"]
    d = r["subdivision"]
    assert d["splits"] == 1 and d["evaluated_child_centers"] == 2
    w = d["observed_max"]
    assert w["offsets_rad"] == {"j2_shoulder":-math.pi/2,"j3_elbow":0.}
    assert w["error_m"] == pytest.approx(math.sqrt(2)*.6)
    assert math.dist(w["tcp_m"],w["nominal_tcp_m"]) == pytest.approx(w["error_m"])


def test_subdivision_budget_and_global_bound_cover_all_original_pose_boxes():
    from itertools import product
    joints = [("j2_shoulder",math.tau),("j3_elbow",math.tau)]
    poses = {"straight":[0]*6,"bent":[0,.5,-1,0,.5,0]}
    limited = backlash_sweep(joints,1.6,waypoints=poses,max_splits=1)
    result = backlash_sweep(joints,1.6,waypoints=poses,max_splits=40)
    assert limited["verdict"] == "inconclusive" and limited["subdivision"]["splits"] == 1
    assert result["verdict"] == "bounded_within_limit"
    report = result["subdivision"]
    assert 1 < report["splits"] < 40
    assert report["continuous_upper_bound_m"] <= 1.6 < result["continuous_play_upper_bound"]["error_m"]
    arm = build_arm()
    for q in poses.values():
        origin = forward_kinematics(arm,q).tool_position()
        for a,b in product([0,.37,-.61,math.pi,-math.pi],repeat=2):
            moved = q.copy()
            moved[1] += a
            moved[2] += b
            assert math.dist(origin,forward_kinematics(arm,moved).tool_position()) <= report["continuous_upper_bound_m"]
    assert backlash_sweep(joints,3.,max_splits=5)["subdivision"]["splits"] == 0


@pytest.mark.parametrize("budget", [-1,1025,True,1.5])
def test_subdivision_budget_validation(budget):
    with pytest.raises(ValueError,match="Subdivision"):
        backlash_sweep([("j2_shoulder",.001)],.1,max_splits=budget)


def test_common_scale_replays_same_forward_bound_and_next_scale_exceeds():
    inputs = [("j2_shoulder",.002),("j3_elbow",.001)]
    r = backlash_sweep(inputs,.0007,size_scale_up_to=2.)
    assert r["verdict"] == "observed_exceedance"
    s = r["common_scale_sizing"]
    assert s["common_scale"] == pytest.approx(.8712094237215828)
    assert s["limiting_constraint"] == "tcp_chord_bound" and s["governing_pose"] == "extended"
    assert s["scaled_full_spans_rad"]["j2_shoulder"] == 2*s["scaled_full_spans_rad"]["j3_elbow"]
    replay = backlash_sweep(list(s["scaled_full_spans_rad"].items()),.0007)
    assert replay["verdict"] == "bounded_within_limit"
    assert replay["continuous_play_upper_bound"]["error_m"] == s["upper_bound_m"] <= .0007
    larger = math.nextafter(s["common_scale"],math.inf)
    assert backlash_sweep([(j,w*larger) for j,w in inputs],.0007)["continuous_play_upper_bound"]["error_m"] > .0007


def test_common_scale_degeneracies_requested_cap_and_one_turn_cap():
    def size(joint, span, cap, allowance):
        return backlash_sweep([(joint,span)],allowance,size_scale_up_to=cap)["common_scale_sizing"]
    assert size("j2_shoulder",.01,3.,0.)["common_scale"] == 0
    zero = size("j2_shoulder",0,8.,0.)
    assert zero["common_scale"] == 8 and zero["scaled_full_spans_rad"]["j2_shoulder"] == 0
    assert zero["limiting_constraint"] == "requested_scale_ceiling"
    axial = size("j6_tool_roll",math.pi,3.,0.)
    assert axial["common_scale"] == 2. and axial["limiting_constraint"] == "one_turn_domain"
    assert axial["scaled_full_spans_rad"]["j6_tool_roll"] == math.tau
    # A larger design factor can pass with nonzero sensitivity.
    assert size("j2_shoulder",.001,2.,.01)["common_scale"] == 2.


def test_common_scale_sizes_pose_sums_not_sum_of_independent_maxima():
    from projects.manipulator.backlash_sweep import _size_scale
    spans = {"a":.1,"b":.1}
    s = _size_scale(spans,{"first":[1.,0.],"second":[0.,2.]},.05,10.)
    assert s["governing_pose"] == "second"
    assert s["common_scale"] == pytest.approx(4*math.asin(.05/4)/.1)


@pytest.mark.parametrize("cap", [0,-1,True,float("inf"),float("nan")])
def test_invalid_sizing_ceiling(cap):
    with pytest.raises(ValueError,match="scale ceiling"):
        backlash_sweep([("j2_shoulder",.01)],.1,size_scale_up_to=cap)


def test_orthogonal_full_frame_play_witness_and_continuous_bound():
    # Composition of orthogonal 0.1-rad turns has quaternion scalar cos(.05)^2.
    r = backlash_sweep([("j2_shoulder",.2),("j4_wrist_roll",.2)], 1.,
                       waypoints={"extended":[0]*6}, orientation_limit_rad=.15)
    angular = r["frame_orientation"]
    assert angular["observed_corner_max"]["error_rad"] == pytest.approx(2*math.acos(math.cos(.05)**2))
    assert angular["continuous_upper_bound_rad"] == .2 and angular["verdict"] == "inconclusive"
    with pytest.raises(ValueError, match="orientation limit"):
        backlash_sweep([("j2_shoulder",0.)], 1., orientation_limit_rad=math.nan)


def test_axis_pointing_excludes_roll_and_preserves_transverse_rotation():
    play = [("j6_tool_roll", .2), ("j2_shoulder", 0.)]
    opts = dict(waypoints={"extended":[0]*6}, orientation_limit_rad=.05)
    roll = backlash_sweep(play, 1., **opts, pointing=(2.,0.,0.,0.))
    assert roll["frame_orientation"]["observed_corner_max"]["error_rad"] == pytest.approx(.1)
    axis = roll["axis_pointing"]
    assert axis["verdict"] == "bounded_within_limit" and axis["continuous_play_upper_bound"]["error_rad"] == 0.
    transverse = backlash_sweep(play, 1., **opts, pointing=(0.,2.,0.,.05))["axis_pointing"]
    assert transverse["verdict"] == "observed_exceedance"
    assert transverse["observed_corner_max"]["pointing_error_rad"] == pytest.approx(.1)
    with pytest.raises(ValueError, match="nonzero"):
        backlash_sweep(play, 1., **opts, pointing=(0.,0.,0.,.05))


def test_inverse_pointing_play_budget_replays_boundary_and_parallel_axis():
    spans = [("j2_shoulder",.002),("j3_elbow",.001)]
    opts = dict(waypoints={"extended":[0]*6}, pointing=(1.,0.,0.,.0009))
    result = backlash_sweep(spans,.001,size_scale_up_to=2.,**opts)
    sized = result["axis_pointing"]["common_scale_sizing"]
    assert sized["common_scale"] == pytest.approx(.0009 / ((.002+.001)/2))
    assert sized["common_scale"] == result["position_and_pointing_scale"]
    assert sized["common_scale"] < result["common_scale_sizing"]["common_scale"]
    assert sized["limiting_constraint"] == "pointing_angle_bound" and sized["governing_pose"] == "extended"
    replay = backlash_sweep(list(sized["scaled_full_spans_rad"].items()),.001,**opts)
    assert replay["verdict"] == replay["axis_pointing"]["verdict"] == "bounded_within_limit"
    above = math.nextafter(sized["common_scale"], math.inf)
    over = backlash_sweep([(j,w*above) for j,w in spans],.001,**opts)
    assert over["axis_pointing"]["continuous_play_upper_bound"]["error_rad"] > .0009
    parallel = backlash_sweep(spans,.001,size_scale_up_to=2.,waypoints=opts["waypoints"],pointing=(0.,0.,1.,0.))
    assert parallel["axis_pointing"]["common_scale_sizing"]["common_scale"] == 2.
    assert parallel["position_and_pointing_scale"] == parallel["common_scale_sizing"]["common_scale"]
    zero = backlash_sweep(spans,.001,size_scale_up_to=2.,waypoints=opts["waypoints"],pointing=(1.,0.,0.,0.))
    assert zero["axis_pointing"]["common_scale_sizing"]["common_scale"] == 0.


def test_single_joint_remaining_budget_keeps_elbow_fixed_and_replays_forward():
    a,b = "j2_shoulder","j3_elbow"
    spans = [(a,.002),(b,.001)]
    opts = dict(waypoints={"extended":[0]*6}, pointing=(1.,0.,0.,.0009))
    report = backlash_sweep(spans,.001,size_joint=a,**opts)["single_joint_sizing"]
    width = report["maximum_full_span_rad"]
    assert report["fixed_full_spans_rad"] == {b:.001}
    assert width == pytest.approx(2*.0009 - .001) and report["status"] == "bounded_within_limit"
    replay = backlash_sweep([(a,width),(b,.001)],.001,**opts)
    assert replay["continuous_play_upper_bound"]["error_m"] == report["sized_bounds"]["position_m"]["bound"]
    assert replay["axis_pointing"]["verdict"] == "bounded_within_limit"
    larger = backlash_sweep([(a,math.nextafter(width,math.inf)),(b,.001)],.001,**opts)
    assert larger["axis_pointing"]["continuous_play_upper_bound"]["error_rad"] > .0009
    failed = backlash_sweep([(a,0.),(b,.002)],.001,size_joint=a,**opts)["single_joint_sizing"]
    assert failed["maximum_full_span_rad"] is None and failed["status"] == "fixed_play_bound_exceeds_limit"
    assert failed["fixed_play_bounds"]["pointing_rad"]["bound"] == pytest.approx(.001)
    pos = backlash_sweep([(a,0.)],.0001,size_joint=a,waypoints=opts["waypoints"])["single_joint_sizing"]
    assert pos["maximum_full_span_rad"] == pytest.approx(4*math.asin(.0001/1.2))
    with pytest.raises(ValueError,match="Adjustable joint"):
        backlash_sweep(spans,.001,size_joint="j6_tool_roll")


def test_replacement_catalog_orders_unique_spans_and_preserves_boundary():
    spans = [("j2_shoulder",.002),("j3_elbow",.001)]
    opts = dict(waypoints={"extended":[0]*6}, pointing=(1.,0.,0.,.0009), size_joint="j2_shoulder")
    result = backlash_sweep(spans,.001,replacement_spans_rad=[.001,.0008,.0005,.0008],**opts)
    catalog = result["single_joint_sizing"]["catalog"]
    assert [row["full_span_rad"] for row in catalog] == [.0005,.0008,.001]
    assert [row["verdict"] for row in catalog] == ["bounded_within_limit","bounded_within_limit","observed_exceedance"]
    assert catalog[-1]["checks"]["axis_pointing"]["observed_corner_max"]["pointing_error_rad"] == pytest.approx(.001)
    with pytest.raises(ValueError,match="Replacement catalog"):
        backlash_sweep(spans,.001,replacement_spans_rad=[float("nan")],**opts)


def test_replacement_catalog_distinguishes_bound_only_from_interior_witness():
    spans = [("j2_shoulder",math.tau),("j3_elbow",math.tau)]
    opts = dict(waypoints={"straight":[0]*6},size_joint="j2_shoulder",replacement_spans_rad=[math.tau])
    def candidate(**extra):
        return backlash_sweep(spans,.7,**opts,**extra)["single_joint_sizing"]["catalog"][0]
    assert candidate()["verdict"] == "inconclusive"
    refined = candidate(max_splits=32)
    assert refined["verdict"] == "observed_exceedance"
    assert refined["checks"]["position"]["observed_max"]["error_m"] > .7
