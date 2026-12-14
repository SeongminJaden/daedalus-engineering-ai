"""Analytical holding limits of the two-link planar arm, with gravity along -Y."""

from math import acos, inf, nan, pi

import pytest

from core.assembly import STANDARD_GRAVITY, static_payload_envelope
from projects.robotic_arm.arm import build_arm


DENSITY = 2810.0
G = STANDARD_GRAVITY
# Compute both hollow-section masses directly from the drawing dimensions.
M1 = DENSITY * .30 * (.020 * .040 - .016 * .036)
M2 = DENSITY * .25 * (.016 * .032 - .012 * .028)
LIMITS = {"shoulder": 12., "elbow": 8.}


@pytest.mark.parametrize("margin", [1., 1.5])
def test_horizontal_shoulder_includes_both_links_and_torque_margin(margin):
    result = static_payload_envelope(build_arm(), {"reach": [0., 0.]}, LIMITS,
                                     DENSITY, margin=margin)
    own_moment = G * (.15 * M1 + .425 * M2)
    expected = (LIMITS["shoulder"] / margin - own_moment) / (.55 * G)
    assert result.feasible
    assert result.min_payload_kg == 0
    assert result.max_payload_kg == pytest.approx(expected)
    assert result.limiting_joint == "shoulder"
    assert result.limiting_pose == "reach"
    assert result.accepts(0.)
    assert result.accepts(result.max_payload_kg)
    assert not result.accepts(expected + 1e-5)


def test_reversed_horizontal_forearm_limits_a_set_of_poses():
    # At the second station only the forearm points along -X.
    poses = {"park": [pi / 2, 0.], "return": [pi / 2, pi / 2], "lift": [0., pi / 2]}
    result = static_payload_envelope(build_arm(), poses, {"elbow": 2., "shoulder": 20.},
                                     DENSITY)
    assert result.max_payload_kg == pytest.approx(2. / (.25 * G) - M2 / 2)
    assert (result.limiting_pose, result.limiting_joint) == ("return", "elbow")


def test_counterbalancing_payload_can_require_a_positive_minimum():
    # Elbow at x=0.15 m, tool at x=-0.10 m. The payload opposes self-weight.
    poses = {"folded": [pi / 3, 2 * pi / 3]}
    result = static_payload_envelope(build_arm(), poses, {"shoulder": .08, "elbow": 8.},
                                     DENSITY)
    own_moment = G * (.075 * M1 + .025 * M2)
    assert result.feasible
    assert (result.min_limiting_joint, result.min_limiting_pose) == ("shoulder", "folded")
    assert result.min_payload_kg == pytest.approx((own_moment - .08) / (.10 * G))
    assert result.max_payload_kg == pytest.approx((own_moment + .08) / (.10 * G))
    assert not result.accepts(0.)
    assert result.accepts(own_moment / (.10 * G))


def test_vertical_arm_has_no_gravity_payload_moment():
    result = static_payload_envelope(build_arm(), {"park": [pi / 2, 0.]}, LIMITS, DENSITY)
    assert result.feasible
    assert result.min_payload_kg == 0
    assert result.max_payload_kg is None
    assert result.accepts(1000.)


def test_payload_above_shoulder_cannot_relieve_excess_self_weight():
    angle = acos(.25 / .30)
    poses = {"overhead": [angle, pi - angle]}
    result = static_payload_envelope(build_arm(), poses, {"shoulder": .01, "elbow": 8.},
                                     DENSITY)
    assert not result.feasible
    assert result.min_payload_kg is None
    assert result.max_payload_kg is None
    assert not result.accepts(0.)


@pytest.mark.parametrize("pose", [[0.], [0., 2.61], [nan, 0.], [0., inf]])
def test_invalid_joint_coordinates(pose):
    with pytest.raises(ValueError):
        static_payload_envelope(build_arm(), {"invalid": pose}, LIMITS, DENSITY)


@pytest.mark.parametrize("limits", [
    {"shoulder": 12.},
    {**LIMITS, "wrist": 1.},
    {**LIMITS, "elbow": -1.},
    {**LIMITS, "elbow": nan},
    {**LIMITS, "shoulder": inf},
])
def test_invalid_joint_limits(limits):
    with pytest.raises(ValueError):
        static_payload_envelope(build_arm(), {"reach": [0., 0.]}, limits, DENSITY)


@pytest.mark.parametrize("shoulder,wrist,expected_joint,passes", [
    (25, 6, "j2_shoulder", False),
    (30, 6, "j5_wrist_pitch", False),
    (30, 8, "j3_elbow", True),
])
def test_six_axis_design_tradeoff(shoulder, wrist, expected_joint, passes):
    from projects.manipulator.payload import screen

    result = screen([10, shoulder, 18, 5, wrist, 5])
    assert result["limiting_joint"] == expected_joint
    assert result["target_within_static_limits"] is passes


@pytest.mark.parametrize("margin", [0., .9, inf, nan])
def test_invalid_margin(margin):
    with pytest.raises(ValueError):
        static_payload_envelope(build_arm(), {"reach": [0., 0.]}, LIMITS,
                                DENSITY, margin=margin)


@pytest.mark.parametrize("offset_y", [-.06, .06])
def test_tool_offset_rotates_with_bent_forearm(offset_y):
    # Forearm points up. Local +Y points left, so the tool's horizontal
    # lever about the shoulder is 0.30 - offset_y, the payload's is 0.30.
    tool_kg = .5
    result = static_payload_envelope(
        build_arm(), {"bent": [0., pi / 2]}, LIMITS, DENSITY, margin=1.3,
        tool_mass_kg=tool_kg, tool_com_m=(.08, offset_y, 0.))
    fixed = G * (.15 * M1 + .30 * M2 + tool_kg * (.30 - offset_y))
    assert result.max_payload_kg == pytest.approx((12. / 1.3 - fixed) / (.30 * G))
    assert result.limiting_joint == "shoulder"


def test_tool_can_overload_vertical_wrist_with_zero_payload_lever():
    # A 1 kg tool 0.1 m to the left requires 0.981 N m at the elbow.
    result = static_payload_envelope(
        build_arm(), {"park": [pi / 2, 0.]}, {"shoulder": 10., "elbow": .9},
        DENSITY, tool_mass_kg=1., tool_com_m=(0., .1, 0.))
    assert not result.feasible
    assert not result.accepts(0.)


def test_centred_tool_consumes_its_own_mass_in_additional_capacity():
    from projects.manipulator.payload import screen

    limits = [10, 30, 18, 5, 8, 5]
    bare = screen(limits)
    centred = screen(limits, tool_mass_kg=.5)
    assert centred["max_payload_kg"] == pytest.approx(bare["max_payload_kg"] - .5)
    assert bare["target_within_static_limits"]
    assert not centred["target_within_static_limits"]


@pytest.mark.parametrize("mass,offset", [
    (-.1, [0., 0., 0.]), (nan, [0., 0., 0.]), (inf, [0., 0., 0.]),
    (1., [0., 0.]), (1., [[0., 0., 0.]]), (1., [0., nan, 0.]), (0., [0., 0., inf]),
])
def test_invalid_tool_properties(mass, offset):
    with pytest.raises(ValueError, match="tool"):
        static_payload_envelope(build_arm(), {"reach": [0., 0.]}, LIMITS, DENSITY,
                                tool_mass_kg=mass, tool_com_m=offset)


def test_six_axis_cli_reports_tool_and_unrounded_capacity():
    import json
    import subprocess
    import sys

    result = subprocess.check_output([
        sys.executable, "-m", "projects.manipulator.payload",
        "--limits-nm", "10", "30", "18", "5", "8", "5",
        "--tool-mass-kg", "0.5", "--tool-com-m", "0.08", "0.04", "0",
        "--target-kg", "2.5",
    ], timeout=15)
    record = json.loads(result)
    assert record["tool_mass_kg"] == .5
    assert record["tool_com_m"] == [.08, .04, 0.]
    assert record["max_payload_kg"] == pytest.approx(2.49996411135)
    assert record["limiting_joint"] == "j3_elbow"
    assert record["limiting_pose"] == "extended"
    assert not record["target_within_static_limits"]


def test_target_torque_uses_each_joints_own_worst_pose_and_signed_moment():
    # The first station carries the tool to the left of the elbow.
    # The second points the forearm up, rotating local +Y toward world -X.
    poses = {"return": [pi / 2, pi / 2], "lift": [0., pi / 2]}
    result = static_payload_envelope(
        build_arm(), poses, LIMITS, DENSITY, margin=1.3, target_kg=3.,
        tool_mass_kg=.5, tool_com_m=(.08, .04, 0.))
    shoulder, elbow = result.joint_requirements
    expected_shoulder = 1.3 * G * (.15 * M1 + .30 * M2 + .26 * .5 + .30 * 3)
    expected_elbow = 1.3 * G * (.125 * M2 + .33 * .5 + .25 * 3)
    assert (shoulder.joint, shoulder.limiting_pose) == ("shoulder", "lift")
    assert (elbow.joint, elbow.limiting_pose) == ("elbow", "return")
    assert shoulder.required_nm == pytest.approx(expected_shoulder)
    assert elbow.required_nm == pytest.approx(expected_elbow)
    assert shoulder.spare_nm == pytest.approx(12. - expected_shoulder)
    assert elbow.spare_nm == pytest.approx(8. - expected_elbow)


def test_zero_target_reports_fixed_load_even_when_no_payload_is_feasible():
    result = static_payload_envelope(
        build_arm(), {"park": [pi / 2, 0.]}, {"shoulder": 10., "elbow": .9},
        DENSITY, target_kg=0., tool_mass_kg=1., tool_com_m=(0., .1, 0.))
    assert not result.feasible
    shoulder, elbow = result.joint_requirements
    assert shoulder.spare_nm == pytest.approx(10. - .1 * G)
    assert elbow.spare_nm == pytest.approx(.9 - .1 * G)


def test_six_axis_upgrades_must_cover_both_shortfalls():
    from projects.manipulator.payload import screen

    def check(shoulder, elbow):
        return screen([10, shoulder, elbow, 5, 8, 5], target_kg=3.,
                      tool_mass_kg=.5, tool_com_m=(.08, .04, 0.))

    base = check(30, 18)
    deficits = {row["joint"] for row in base["joint_requirements"] if row["spare_nm"] < 0}
    assert deficits == {"j2_shoulder", "j3_elbow"}
    assert not check(32, 18)["target_within_static_limits"]
    assert not check(30, 21)["target_within_static_limits"]
    assert check(32, 21)["target_within_static_limits"]


@pytest.mark.parametrize("target", [-.1, inf, nan])
def test_reject_invalid_target_torque_mass(target):
    with pytest.raises(ValueError, match="target"):
        static_payload_envelope(build_arm(), {"reach": [0., 0.]}, LIMITS, DENSITY,
                                target_kg=target)


def test_named_waypoint_cli_finds_midpath_overload(tmp_path):
    import json
    import subprocess
    import sys

    path = tmp_path / "path.json"
    path.write_text('{"pick":[0,-0.8,0,0,0,0],"place":[0,0.8,0,0,0,0]}')
    command = [sys.executable, "-m", "projects.manipulator.payload",
               "--limits-nm", "10", "25", "18", "5", "8", "5", "--waypoints", path]
    ends = json.loads(subprocess.check_output(command, timeout=15))
    middle = json.loads(subprocess.check_output(command + ["--interior-samples", "1"], timeout=15))
    assert ends["target_within_static_limits"]
    assert ends["max_payload_kg"] == pytest.approx(4.08836163)
    assert not middle["target_within_static_limits"]
    assert middle["max_payload_kg"] == pytest.approx(2.66558232)
    assert middle["limiting_joint"] == "j2_shoulder"
    assert middle["limiting_pose"] == "segment-1@1/2"
    assert middle["poses_rad"]["segment-1@1/2"] == [0.] * 6
    assert middle["joint_requirements"][1]["spare_nm"] == pytest.approx(-2.55802335)


def test_multiple_segments_keep_file_order_and_shared_endpoint_once():
    from projects.manipulator.payload import screen

    poses = {"z": [-1.] * 6, "a": [1.] * 6, "b": [2.] * 6}
    result = screen([30.] * 6, waypoints=poses, interior_samples=1)
    assert result["sample_count"] == 5
    assert list(result["poses_rad"]) == ["z", "segment-1@1/2", "a", "segment-2@1/2", "b"]
    assert result["poses_rad"]["segment-2@1/2"] == [1.5] * 6


@pytest.mark.parametrize("content", ['{', 'null', '[]', '{"a":[],"a":[]}', ' ' * 65537])
def test_invalid_waypoint_file(tmp_path, content):
    from projects.manipulator.payload import load_waypoints

    path = tmp_path / "path.json"
    path.write_text(content)
    with pytest.raises(ValueError):
        load_waypoints(path)


@pytest.mark.parametrize("poses", [
    {}, {" ": [0.] * 6}, {"a": [0.] * 5}, {"a": [0.] * 7}, {"a": [3.15] * 6},
    {"a": [nan] * 6}, {"a": [inf] * 6}, {"a": [True] * 6}, {"a": ["0"] * 6},
    {"a": [0.] * 6, "segment-1@1/2": [1.] * 6},
])
def test_invalid_waypoints(poses):
    from projects.manipulator.payload import screen

    with pytest.raises(ValueError):
        screen([30.] * 6, waypoints=poses, interior_samples=1)


@pytest.mark.parametrize("samples", [-1, 1.5, True, 127, 10**12])
def test_reject_invalid_or_excessive_sample_count(samples):
    from projects.manipulator.payload import screen

    poses = {name: [0.] * 6 for name in ("start", "via", "end")}
    with pytest.raises(ValueError):
        screen([30.] * 6, waypoints=poses, interior_samples=samples)


def test_offset_payload_lever_rotates_independently_of_fixed_tool():
    # Vertical forearm: tool-local +y projects left, +x points upward.
    result = static_payload_envelope(build_arm(), {"folded":[0.,pi/2]}, LIMITS, DENSITY,
                tool_mass_kg=.5, tool_com_m=(.08,.04,0.), payload_com_m=(.09,-.06,0.))
    bias = G*(.15*M1+.30*M2+.5*(.30-.04))
    assert result.max_payload_kg == pytest.approx((12.-bias)/(G*(.30+.06)))
    for bad in ((0.,0.),(0.,float("nan"),0.)):
        with pytest.raises(ValueError, match="payload centre"):
            static_payload_envelope(build_arm(), {"q":[0.,0.]}, LIMITS,DENSITY,payload_com_m=bad)


def test_combined_elastic_and_gear_play_budget_changes_thin_wall_verdict():
    from math import cos, hypot, sin
    from projects.manipulator.arm import Section
    from projects.manipulator.payload import screen
    opts = dict(target_kg=20.,waypoints={"extended":[0]*6}, elastic_play_spans=[("j2_shoulder",.001)],
                elastic_play_limit_m=.0008, section_overrides={"upper_arm":Section(.08,.06,.0012),
                                                               "forearm":Section(.07,.05,.0012)})
    r = screen([50,180,150,50,60,50], **opts)
    base, thin = [r[k]["elastic_backlash_budget"] for k in ("baseline","candidate")]
    assert base["verdict"] == "bounded_within_limit" and thin["verdict"] == "observed_exceedance"
    row = thin["poses"]["extended"]
    assert max(row["elastic_m"], row["backlash_bound_m"]) < .0008
    assert row["backlash_bound_m"] == pytest.approx(2*.6*sin(.0005/2))
    expected = hypot(.6*(1-cos(.0005)), .6*sin(.0005)+row["elastic_m"])
    assert row["sampled_combined_m"] == pytest.approx(expected, abs=1e-14)
    assert row["sampled_combined_m"] <= thin["peak_bound_m"]
    with pytest.raises(ValueError, match="combined elastic-play"):
        screen([50,180,150,50,60,50], elastic_play_limit_m=.0008)


def test_elastic_play_budget_pairs_pose_bounds_before_maximizing():
    from projects.manipulator.payload import _elastic_play_budget
    def sample(b):
        return dict(continuous_play_upper_bound={"error_m":b},
                    observed_corner_max=dict(tcp_m=[0,b,0],nominal_tcp_m=[0,0,0],offsets_rad={}))
    response = {"poses": {name:dict(magnitude_m=e,total_world_m=[e,0,0]) for name,e in [("p",.4),("q",.1)]}}
    r = _elastic_play_budget(response, {"p":sample(.1),"q":sample(.5)}, .55)
    assert r["peak_bound_m"] == pytest.approx(.6) and r["governing_pose"] == "q"
    assert r["verdict"] == "inconclusive"


def test_separate_probe_weight_reproduces_static_wrench_at_eccentric_tcp():
    import numpy as np
    import pytest
    from projects.manipulator.arm import Section
    from projects.manipulator.payload import screen

    payload = np.array([.08,.04,.02])
    tool = np.array([.05,0.,0.])
    kwargs = dict(waypoints={"primary":[0,.5,-1,.2,.5,.3],"extended":[0]*6,"folded":[0,.7,-1.4,0,.7,0]},
                  interior_samples=3,section_overrides={"forearm":Section(.07,.05,.0034)},
                  tcp_bending_limit=[.1,0,0,.00037],forearm_stress_limit_pa=7e6)
    limits = [10,182,130,15,66,15]
    def evaluate(mass,center,fixed):
        return screen(limits,mass,1.,tool_mass_kg=fixed,tool_com_m=tool,payload_com_m=center,**kwargs)["candidate"]
    bare = evaluate(20.,payload,0.)
    separate = evaluate(20.,payload,.5)
    equivalent = evaluate(20.5,(20.*payload+.5*tool)/20.5,0.)
    assert bare["tcp_bending"]["passes"] and not separate["tcp_bending"]["passes"]
    assert separate["tcp_bending"]["peak_m"] == pytest.approx(.000373079458)
    assert separate["forearm_root_normal_stress"]["passes"]
    assert separate["forearm_root_normal_stress"]["peak_pa"] == pytest.approx(6785338.6044)
    for pose,row in separate["tool_bending"]["poses"].items():
        assert row["total_world_m"] == pytest.approx(equivalent["tool_bending"]["poses"][pose]["total_world_m"],abs=1e-15)
    for key,metric in (("tcp_bending","peak_m"),("forearm_root_normal_stress","peak_pa")):
        assert separate[key][metric] == pytest.approx(equivalent[key][metric],rel=1e-12)


def test_tcp_tool_mass_limits_on_actual_sections_replay_in_static_solver():
    from projects.manipulator.arm import Section
    from projects.manipulator.payload import screen
    def case(wall,mass):
        return screen([10,182,130,15,66,15],20.,1.,tool_mass_kg=mass,tool_com_m=[.05,0,0],payload_com_m=[.08,.04,.02],
                      waypoints={"primary":[0,.5,-1,.2,.5,.3],"extended":[0]*6,"folded":[0,.7,-1.4,0,.7,0]},
                      interior_samples=3,section_overrides={"forearm":Section(.07,.05,wall)},
                      tcp_bending_limit=[.1,0,0,.00037],size_tool_mass=True)["candidate"]
    for wall,expected in ((.0034,.317195332107),(.0035,.543286573527)):
        interval = case(wall,.5)["tcp_tool_mass_interval"]
        assert interval["minimum_kg"] == 0. and interval["maximum_kg"] == pytest.approx(expected)
        assert interval["upper_poses"] == ["extended"]
        assert case(wall,expected-1e-6)["tcp_bending"]["passes"]
        assert not case(wall,expected+1e-6)["tcp_bending"]["passes"]


def test_tcp_tool_mass_handles_offset_rotations_cancellation_and_no_response():
    import numpy as np
    from projects.manipulator.payload_bending import tcp_tool_mass_interval
    def sample(y,angle):
        return dict(displacement_tool_m=[0,y,0],rotation_tool_rad=[0,0,angle])
    zero = sample(0,0)
    tcp = np.array([.1,0,0])
    b = {"a":sample(-.003,0),"b":sample(-.004,0)}
    slopes = {name:sample(0,.01) for name in b}
    result = tcp_tool_mass_interval(b,slopes,tcp,.001)
    assert (result["minimum_kg"],result["maximum_kg"]) == pytest.approx((3.,4.))
    assert result["lower_poses"] == ["b"] and result["upper_poses"] == ["a"]
    assert not tcp_tool_mass_interval(b,slopes,tcp,.0001)["feasible"]
    assert tcp_tool_mass_interval({"a":zero},{"a":zero},tcp,0.)["maximum_kg"] is None
    assert tcp_tool_mass_interval({"a":b["a"]},{"a":zero},tcp,.001)["empty_poses"] == ["a"]


def test_joint_tcp_and_stress_tool_mass_replays_governing_physical_corner():
    from projects.manipulator.arm import Section
    from projects.manipulator.payload import screen
    def evaluate(limit,mass):
        return screen([10,182,130,15,66,15],20.,1.,tool_mass_kg=mass,tool_com_m=[.05,0,0],payload_com_m=[.08,.04,.02],
                      waypoints={"primary":[0,.5,-1,.2,.5,.3],"extended":[0]*6,"folded":[0,.7,-1.4,0,.7,0]},
                      interior_samples=3,section_overrides={"forearm":Section(.07,.05,.0034)},
                      tcp_bending_limit=[.1,0,0,.00037],size_tool_mass=True,forearm_stress_limit_pa=limit)["candidate"]
    loose = evaluate(7e6,0.)
    tight = evaluate(6.7e6,.5)
    assert loose["tcp_tool_mass_interval"] == tight["tcp_tool_mass_interval"]
    assert loose["tcp_and_forearm_tool_mass_interval"]["max_constraint"] == "tcp_bending"
    combined = tight["tcp_and_forearm_tool_mass_interval"]
    assert (combined["max_pose"],combined["max_corner"]["corner"],combined["max_corner"]["stress_side"]) == ("primary","+y,+z","tension")
    bound = combined["maximum_kg"]
    assert bound == pytest.approx(.210481236679)
    assert evaluate(6.7e6,bound-1e-6)["forearm_root_normal_stress"]["passes"]
    above = evaluate(6.7e6,bound+1e-6)
    assert above["tcp_bending"]["passes"] and not above["forearm_root_normal_stress"]["passes"]
    assert not evaluate(1.,0.)["tcp_and_forearm_tool_mass_interval"]["feasible"]


def test_tool_mass_holding_intersection_replays_fixed_workpiece_and_torque_margin():
    from projects.manipulator.arm import Section
    from projects.manipulator.payload import screen
    def evaluate(mass, margin=1.1, stress=7e6, shoulder=152.):
        return screen([10,shoulder,130,15,66,15],20.,margin,tool_mass_kg=mass,tool_com_m=[.05,0,0],payload_com_m=[.08,.04,.02],
                      waypoints={"primary":[0,.5,-1,.2,.5,.3],"extended":[0]*6,"folded":[0,.7,-1.4,0,.7,0]},
                      interior_samples=3,section_overrides={"forearm":Section(.07,.05,.0034)},
                      tcp_bending_limit=[.1,0,0,.00037],size_tool_mass=True,forearm_stress_limit_pa=stress)["candidate"]
    result = evaluate(.5)
    limit = result["structural_and_holding_tool_mass_interval"]
    bound = limit["maximum_kg"]
    assert bound == pytest.approx(.22209311535)
    assert (limit["max_joint"],limit["max_pose"]) == ("j2_shoulder","extended")
    assert limit["max_constraint"] == "holding_torque"
    for mass, passes in ((bound-1e-6,True),(bound+1e-6,False)):
        row = evaluate(mass)
        assert row["target_within_static_limits"] == passes and row["tcp_bending"]["passes"]
        assert row["forearm_root_normal_stress"]["passes"]
    assert evaluate(0.,stress=None)["structural_and_holding_tool_mass_interval"]["max_joint"] == "j2_shoulder"
    assert evaluate(0.,margin=1.)["structural_and_holding_tool_mass_interval"]["max_constraint"] == "tcp_bending"
    assert evaluate(0.,stress=6.7e6)["structural_and_holding_tool_mass_interval"]["max_constraint"] == "root_normal_stress"
    assert not evaluate(0.,shoulder=10.)["structural_and_holding_tool_mass_interval"]["feasible"]


def test_joint_rating_rows_retain_governing_signed_torque_and_upgrade_only_holding():
    from projects.manipulator.arm import Section
    from projects.manipulator.payload import screen
    def evaluate(shoulder):
        return screen([10,shoulder,130,15,66,15],20.,1.1,tool_mass_kg=.5,tool_com_m=[.05,0,0],payload_com_m=[.08,.04,.02],
                      waypoints={"primary":[0,.5,-1,.2,.5,.3],"extended":[0]*6,"folded":[0,.7,-1.4,0,.7,0]},
                      interior_samples=3,section_overrides={"forearm":Section(.07,.05,.0034)},
                      tcp_bending_limit=[.1,0,0,.00037],report_holding_torques=True)["candidate"]
    result = evaluate(152.)
    requirements = {r["joint"]:r for r in result["joint_requirements"]}
    for joint,row in requirements.items():
        history = {pose:torques[joint] for pose,torques in result["holding_torques_nm"].items()}
        assert row["signed_holding_nm"] == pytest.approx(history[row["limiting_pose"]])
        assert row["required_nm"] == pytest.approx(1.1*max(map(abs,history.values())))
        assert row["required_upgrade_nm"] == pytest.approx(max(0.,row["required_nm"]-row["rating_nm"]))
    assert requirements["j4_wrist_roll"]["signed_holding_nm"] < 0
    assert requirements["j2_shoulder"]["required_upgrade_nm"] == pytest.approx(1.9486149185)
    assert set(j for j,r in requirements.items() if r["required_upgrade_nm"]) == {"j2_shoulder"}
    raised = evaluate(154.)
    assert raised["target_within_static_limits"] and not raised["tcp_bending"]["passes"]


def test_static_stock_selection_with_separate_tool_and_payload_matches_individual_replays():
    from projects.manipulator.arm import Section
    from projects.manipulator.payload import screen
    kwargs = dict(tool_mass_kg=.5,tool_com_m=[.05,0,0],payload_com_m=[.08,.04,.02],
                  waypoints={"primary":[0,.5,-1,.2,.5,.3],"extended":[0]*6,"folded":[0,.7,-1.4,0,.7,0]},
                  interior_samples=3,tcp_bending_limit=[.1,0,0,.00037],forearm_stress_limit_pa=7e6)
    limits = [10,154,130,15,66,15]
    def catalog(walls):
        return screen(limits,20.,1.1,forearm_walls_m=walls,**kwargs)["static_forearm_gauge_selection"]
    result = catalog([.0036,.0034,.0035])
    chosen = result["selected"]
    assert chosen["wall_m"] == .0035 and chosen["extra_mass_vs_lightest_catalog_kg"] == pytest.approx(.0093834562)
    for row in result["options"]:
        separate = screen(limits,20.,1.1,section_overrides={"forearm":Section(.07,.05,row["wall_m"])},**kwargs)["candidate"]
        assert row["forearm_root_normal_stress"] == separate["forearm_root_normal_stress"]
        assert row["tcp_bending"] == separate["tcp_bending"]
        assert bool(row["holding_failures"]) != separate["target_within_static_limits"]
    assert not result["options"][0]["tcp_bending"]["passes"]
    assert result["options"][2]["holding_failures"][0]["joint"] == "j2_shoulder"
    assert catalog([.0034,.0036])["selected"] is None
    with pytest.raises(ValueError,match="distinct"):
        catalog([.0035,.0035])


def test_static_loaded_wall_endpoints_use_actual_geometry_and_all_three_checks():
    from projects.manipulator.payload import screen

    def select(delta,stress=7e6):
        return screen([10,154,130,15,66,15],20.,1.1,tool_mass_kg=.5,tool_com_m=[.05,0,0],payload_com_m=[.08,.04,.02],
                      waypoints={"primary":[0,.5,-1,.2,.5,.3],"extended":[0]*6,"folded":[0,.7,-1.4,0,.7,0]},
                      interior_samples=3,forearm_walls_m=[.0035],forearm_wall_deviations_m=[(.0035,-delta,delta)],
                      tcp_bending_limit=[.1,0,0,.00037],forearm_stress_limit_pa=stress)["static_forearm_gauge_selection"]
    wide = select(.0001)
    assert wide["selected"] is None
    row, = wide["options"]
    assert row["nominal_eligible"]
    thin, thick = row["endpoints"].values()
    assert not thin["tcp_bending"]["passes"] and not thin["holding_failures"]
    assert thick["tcp_bending"]["passes"] and thick["holding_failures"][0]["joint"] == "j2_shoulder"
    narrow = select(.00001)["selected"]
    assert narrow["endpoints"]["minimum"]["tcp_bending"]["peak_m"] == pytest.approx(.00036964832115)
    assert narrow["endpoints"]["minimum"]["forearm_mass_kg"] < narrow["forearm_mass_kg"] < narrow["endpoints"]["maximum"]["forearm_mass_kg"]
    stress_fail = select(.00001,6.63e6)["options"][0]
    assert stress_fail["nominal_eligible"] and not stress_fail["eligible"]
    assert not stress_fail["endpoints"]["minimum"]["forearm_root_normal_stress"]["passes"]


def test_loaded_catalog_selects_lightest_qualifying_outer_profile():
    from projects.manipulator.arm import Section
    from projects.manipulator.payload import screen
    limits = [10,154,130,15,66,15]
    kwargs = dict(tool_mass_kg=.5,tool_com_m=[.05,0,0],payload_com_m=[.08,.04,.02],
                  waypoints={"primary":[0,.5,-1,.2,.5,.3],"extended":[0]*6,"folded":[0,.7,-1.4,0,.7,0]},
                  interior_samples=3,tcp_bending_limit=[.1,0,0,.00037],forearm_stress_limit_pa=7e6)
    gauges = dict(forearm_walls_m=[.0035],forearm_wall_deviations_m=[(.0035,-.0001,.0001)])
    catalog = screen(limits,20.,1.1,**gauges,**kwargs,
                     forearm_profiles_m=[(.07,.05),(.075,.044),(.08,.038)])["static_forearm_gauge_selection"]
    assert [row["eligible"] for row in catalog["options"]] == [False,True,True]
    selected = catalog["selected"]
    assert (selected["outer_height_m"],selected["outer_width_m"]) == (.08,.038)
    assert selected["forearm_mass_kg"] == pytest.approx(.34326485308)
    for row in selected["endpoints"].values():
        separate = screen(limits,20.,1.1,section_overrides={"forearm":Section(.08,.038,row["wall_m"])},**kwargs)["candidate"]
        assert row["tcp_bending"] == separate["tcp_bending"]
        assert row["forearm_root_normal_stress"] == separate["forearm_root_normal_stress"]
        assert separate["target_within_static_limits"]
    with pytest.raises(ValueError,match="distinct forearm profiles"):
        screen(limits,20.,1.1,**gauges,**kwargs,forearm_profiles_m=[(.08,.038),(.08,.038)])


def test_selected_profile_cad_clearance_shares_geometry_and_pose_samples():
    import math
    from geometry.cad_export.kernel import find_kernel
    from projects.manipulator.payload import screen
    if find_kernel() is None:
        pytest.skip("STEP stock clearance needs an optional CAD kernel")
    report = screen([10,154,130,15,66,15],20.,1.1,tool_mass_kg=.5,tool_com_m=[.05,0,0],payload_com_m=[.08,.04,.02],
                    waypoints={"primary":[0,.5,-1,.2,.5,.3],"extended":[0]*6,"folded":[0,.7,-1.4,0,.7,0]},
                    interior_samples=3,tcp_bending_limit=[.1,0,0,.00037],forearm_stress_limit_pa=7e6,
                    forearm_walls_m=[.0035],forearm_profiles_m=[(.07,.05),(.08,.038)],
                    forearm_wall_deviations_m=[(.0035,-.0001,.0001)],check_selected_clearance=True)
    geometry = report["static_forearm_gauge_selection"]["stock_clearance"]
    for key in ("reference","selected"):
        result = geometry[key]
        assert set(result["poses"]) == set(report["poses_rad"])
        assert result["pair_count_per_pose"] == 10 and len(result["adjacent_pairs_excluded"]) == 5
        assert result["forearm_minimum"]["pose"] == "folded"
        assert result["forearm_minimum"]["distance_m"] == pytest.approx(.066005102,abs=1e-8)
        for local in result["poses"].values():
            assert not local["contact_or_overlap"]
            witness = local["forearm_minimum"]
            assert math.dist(*witness["witness_world_m"]) == pytest.approx(witness["distance_m"],abs=1e-8)
    extended = geometry["selected"]["poses"]["extended"]["forearm_minimum"]
    assert extended["links"] == ["base_column","forearm"] and extended["distance_m"] == pytest.approx(.0779570983)
    assert geometry["reference"]["poses"]["extended"]["forearm_minimum"]["distance_m"] == pytest.approx(.0805)


def test_forearm_gap_reselects_stock_and_can_reject_all():
    from geometry.cad_export.kernel import find_kernel
    from projects.manipulator.payload import screen
    if find_kernel() is None:
        pytest.skip("STEP stock clearance needs an optional CAD kernel")
    def select(gap):
        return screen([10,154,130,15,66,15],20.,1.1,tool_mass_kg=.5,tool_com_m=[.05,0,0],payload_com_m=[.08,.04,.02],
                      waypoints={"extended":[0]*6},tcp_bending_limit=[.1,0,0,.00037],forearm_stress_limit_pa=7e6,
                      forearm_walls_m=[.0035],forearm_profiles_m=[(.07,.05),(.075,.044),(.08,.038)],
                      min_forearm_gap_m=gap)["static_forearm_gauge_selection"]
    assert select(None)["selected"]["outer_height_m"] == .08
    result = select(.079)
    assert result["selected"]["outer_height_m"] == .075
    lightest = result["options"][-1]
    assert lightest["static_checks_pass"] and not lightest["eligible"]
    assert lightest["forearm_clearance"]["governing"]["links"] == ["base_column","forearm"]
    assert lightest["forearm_clearance"]["headroom_m"] == pytest.approx(-.001042901724)
    assert select(.081)["selected"] is None


def test_forearm_contact_fails_even_with_zero_required_gap(monkeypatch):
    from projects.manipulator import payload, wall_export
    contact = dict(links=["forearm","base_column"],distance_m=0.,status="overlap",overlap_volume_m3=1e-8)
    monkeypatch.setattr(wall_export,"sampled_stock_gaps",lambda *args:dict(
        forearm_minimum=dict(pose="extended",**contact),poses={"extended":{"forearm_minimum":contact,"contact_or_overlap":[contact]}}))
    catalog = payload.screen([1000]*6,1.,1.,waypoints={"extended":[0]*6},tcp_bending_limit=[0,0,0,1.],
                             forearm_stress_limit_pa=1e10,forearm_walls_m=[.0035],
                             min_forearm_gap_m=0.)["static_forearm_gauge_selection"]
    assert catalog["selected"] is None and catalog["options"][0]["forearm_clearance"]["contacts"][0]["status"] == "overlap"


def test_pose_gap_overrides_bind_by_margin_and_keep_all_structural_samples(monkeypatch):
    from projects.manipulator import payload, wall_export
    seen = []
    def gaps(arm,poses,density):
        seen.append(tuple(poses))
        return dict(poses={pose:dict(forearm_minimum=dict(links=["forearm","base_column"],distance_m=gap),
                                    contact_or_overlap=[]) for pose,gap in zip(poses,[.070,.082])})
    monkeypatch.setattr(wall_export,"sampled_stock_gaps",gaps)
    def study(entries,global_gap):
        return payload.screen([1000]*6,1.,1.,waypoints={"first":[0]*6,"second":[0,.1,0,0,0,0]},
                              tcp_bending_limit=[0,0,0,1.],forearm_stress_limit_pa=1e10,forearm_walls_m=[.0035],
                              min_forearm_gap_m=global_gap,pose_forearm_gaps=entries)
    result = study([("second",.081),("first",.010)],.065)
    check = result["static_forearm_gauge_selection"]["selected"]["forearm_clearance"]
    assert seen[-1] == ("first","second") and result["sample_count"] == 2
    assert check["governing"]["pose"] == "second" and check["headroom_m"] == pytest.approx(.001)
    assert check["poses"]["first"]["required_m"] == .065
    assert study([("second",.083)],.065)["static_forearm_gauge_selection"]["selected"] is None
    only = study([("first",.06)],None)
    assert only["sample_count"] == 2 and list(only["static_forearm_gauge_selection"]["selected"]["forearm_clearance"]["poses"]) == ["first"]
    for invalid in ([("other",0.)],[("first",.01),("first",.02)],[("first",-1.)]):
        with pytest.raises(ValueError,match="distinct sampled pose"):
            study(invalid,.065)


def test_static_profile_export_publishes_selected_dimensions_and_static_only(tmp_path):
    import json
    from geometry.cad_export.kernel import find_kernel
    from projects.manipulator.payload import screen
    from projects.manipulator.wall_export import audit_stock_inertia
    dest = tmp_path/"selected"
    def evaluate(tcp_limit):
        return screen([10,154,130,15,66,15],20.,1.1,tool_mass_kg=.5,tool_com_m=[.05,0,0],payload_com_m=[.08,.04,.02],
                      waypoints={"extended":[0]*6},tcp_bending_limit=[.1,0,0,tcp_limit],forearm_stress_limit_pa=7e6,
                      forearm_walls_m=[.0035],forearm_profiles_m=[(.075,.044)],forearm_wall_deviations_m=[(.0035,-.0001,.0001)],
                      pose_forearm_gaps=[("extended",.079)],export_selected_directory=dest)
    with pytest.raises(ValueError,match="No eligible static"):
        evaluate(0.)
    assert not dest.exists()
    if find_kernel() is None:
        pytest.skip("STEP stock handoff requires a CAD kernel")
    selection = evaluate(.00037)["static_forearm_gauge_selection"]
    manifest_file = dest/"manifest.json"
    manifest = json.loads(manifest_file.read_text())
    assert "motion_gauge_qualification" not in manifest
    evidence = manifest["static_gauge_qualification"]
    assert evidence["gauge"] == json.loads(json.dumps(selection["selected"])) and len(evidence["gauge"]["holding_requirements"]) == 6
    assert evidence["forearm_gap_requirements_m"] == {"extended":.079}
    assert evidence["gauge"]["endpoints"]["minimum"]["forearm_clearance"]["passes"]
    assert manifest["parts"]["forearm"]["outer_height_m"] == .075 and manifest["parts"]["forearm"]["outer_width_m"] == .044
    audited = audit_stock_inertia(dest)
    assert audited["parts"]["forearm"]["mass_kg"] == pytest.approx(.34635732923)
    from projects.manipulator.wall_export import replay_static_nominal
    original = manifest_file.read_bytes()
    nominal = replay_static_nominal(dest)
    assert nominal["pose_count"] == 1 and len(nominal["holding_requirements"]) == 6
    replay = replay_static_nominal(dest,include_endpoints=True)
    assert set(replay["endpoints"]) == {"minimum","maximum"}
    for corruption in ("swapped","torque","stress","tcp"):
        changed = json.loads(original)
        ends = changed["static_gauge_qualification"]["gauge"]["endpoints"]
        if corruption == "swapped":
            ends["minimum"],ends["maximum"] = ends["maximum"],ends["minimum"]
        elif corruption == "torque":
            ends["maximum"]["holding_requirements"][1]["spare_nm"] += .01
        elif corruption == "stress":
            ends["minimum"]["forearm_root_normal_stress"]["pose"] = "missing"
        else:
            ends["minimum"]["tcp_bending"]["headroom_m"] += 1e-6
        manifest_file.write_text(json.dumps(changed))
        with pytest.raises(ValueError,match="endpoint"):
            replay_static_nominal(dest,include_endpoints=True)
    no_endpoints = json.loads(original)
    case = no_endpoints["static_gauge_qualification"]["gauge"]
    del case["endpoints"], case["signed_deviations_m"]
    manifest_file.write_text(json.dumps(no_endpoints))
    assert replay_static_nominal(dest,include_endpoints=True)["endpoints"] == {}
    manifest_file.write_bytes(original)
    for metric, field in (("tcp_bending","peak_m"),("forearm_root_normal_stress","peak_pa"),("holding_requirements","signed_holding_nm")):
        corrupted = json.loads(original)
        row = corrupted["static_gauge_qualification"]["gauge"][metric]
        if metric == "holding_requirements":
            row = row[1]
        row[field] *= -1
        manifest_file.write_text(json.dumps(corrupted))
        with pytest.raises(ValueError,match="Static replay differs"):
            replay_static_nominal(dest)
    manifest_file.write_bytes(original)
    with pytest.raises(FileExistsError):
        evaluate(.00037)
    assert original == manifest_file.read_bytes()
    evidence["gauge"]["outer_width_m"] = .05
    manifest_file.write_text(json.dumps(manifest))
    with pytest.raises(ValueError,match="audited stock dimensions"):
        audit_stock_inertia(dest)


def test_static_holding_com_x_budget_replays_both_signed_ends():
    from projects.manipulator.arm import Section
    from projects.manipulator.payload import screen
    def evaluate(x,tool_mass=.5,shoulder=154., **checks):
        return screen([10,shoulder,130,15,66,15],20.,1.1,tool_mass_kg=tool_mass,tool_com_m=[x,0,0],
                      payload_com_m=[.08,.04,.02],waypoints={"primary":[0,.5,-1,.2,.5,.3],"extended":[0]*6,
                      "folded":[0,.7,-1.4,0,.7,0]},interior_samples=3,section_overrides={"forearm":Section(.075,.044,.0036)},
                      size_tool_com_x=True, **checks)["candidate"]
    result = evaluate(.05)
    interval = result["holding_tool_com_x_interval"]
    assert interval["positive_x_headroom_m"] == pytest.approx(.000950115894)
    assert interval["upper_limiting_joints"] == [{"pose":"extended","joint":"j2_shoulder"}]
    assert {r["joint"] for r in interval["lower_limiting_joints"]} == {"j5_wrist_pitch"}
    for edge,delta in ((interval["minimum_x_m"],1e-6),(interval["maximum_x_m"],-1e-6)):
        assert evaluate(edge+delta)["target_within_static_limits"]
        assert not evaluate(edge-delta)["target_within_static_limits"]
    zero = evaluate(.05,tool_mass=0.)["holding_tool_com_x_interval"]
    assert zero["feasible"] and zero["minimum_x_m"] is zero["maximum_x_m"] is None
    bad = evaluate(.05,tool_mass=0.,shoulder=1.)["holding_tool_com_x_interval"]
    assert not bad["feasible"] and bad["constant_overloads"]


    for displacement, stress, criterion, expected in (
        (370e-6, 7e6, "holding_torque", .050950115894),
        (353.98e-6, 7e6, "tcp_bending", .050317930372),
        (370e-6, 6460500, "forearm_root_normal_stress", .050233530071),
    ):
        checks = dict(tcp_bending_limit=[.1, 0, 0, displacement], forearm_stress_limit_pa=stress)
        span = evaluate(.05, **checks)["structural_and_holding_tool_com_x_interval"]
        assert span["upper"]["criterion"] == criterion
        assert span["maximum_x_m"] == pytest.approx(expected, abs=1e-10)
        for delta in (-1e-6, 1e-6):
            replay = evaluate(expected + delta, **checks)
            passes = (replay["target_within_static_limits"] and replay["tcp_bending"]["passes"]
                      and replay["forearm_root_normal_stress"]["passes"])
            assert passes == (delta < 0)


def test_tool_x_redistribution_structural_bounds_and_common_stock_replay():
    from projects.manipulator.arm import Section
    from projects.manipulator.payload import screen
    def analyze(x,tolerance=.00037,stress=7e6,catalog=False):
        opts = dict(forearm_walls_m=[.0035],forearm_profiles_m=[(.075,.044)],
                    forearm_wall_deviations_m=[(.0035,-.0001,.0001)]) if catalog else dict(
                        section_overrides={"forearm":Section(.075,.044,.0036)})
        return screen([10,154,130,15,66,15],20.,1.1,tool_mass_kg=.5,tool_com_m=[x,0,0],payload_com_m=[.08,.04,.02],
                      waypoints={"primary":[0,.5,-1,.2,.5,.3],"extended":[0]*6,"folded":[0,.7,-1.4,0,.7,0]},
                      interior_samples=3,tcp_bending_limit=[.1,0,0,tolerance],forearm_stress_limit_pa=stress,
                      size_tool_com_x=True,**opts)
    s = analyze(.05,catalog=True)["static_forearm_gauge_selection"]["selected"]["common_tool_com_x_interval"]
    assert s["maximum_x_m"] == pytest.approx(.050950115894)
    assert s["upper_witnesses"][0]["stock"] == "maximum"
    for tolerance,stress,key,flag in ((.00035398,7e6,"tcp_bending","tcp_bending"),
                                      (.00037,6460500.,"forearm_root_normal_stress","forearm_root_normal_stress")):
        row = analyze(.05,tolerance,stress)["candidate"]["structural_and_holding_tool_com_x_interval"]
        assert row["upper"]["criterion"] == key
        x = row["maximum_x_m"]
        assert analyze(x-1e-6,tolerance,stress)["candidate"][flag]["passes"]
        assert not analyze(x+1e-6,tolerance,stress)["candidate"][flag]["passes"]
    outside = analyze(.052,catalog=True)["static_forearm_gauge_selection"]
    assert outside["selected"] is None and outside["options"][0]["common_tool_com_x_interval"]["feasible"]


def test_tool_x_tolerance_is_catalog_gate_and_blocks_failed_export(tmp_path):
    from projects.manipulator.payload import screen
    def catalog(x,tol,**extra):
        return screen([10,154,130,15,66,15],20.,1.1,tool_mass_kg=.5,tool_com_m=[x,0,0],payload_com_m=[.08,.04,.02],
                      waypoints={"primary":[0,.5,-1,.2,.5,.3],"extended":[0]*6,"folded":[0,.7,-1.4,0,.7,0]},interior_samples=3,
                      forearm_walls_m=[.0035],forearm_profiles_m=[(.075,.044)],forearm_wall_deviations_m=[(.0035,-.0001,.0001)],
                      tcp_bending_limit=[.1,0,0,.00037],forearm_stress_limit_pa=7e6,tool_com_x_tolerance_m=tol,
                      **extra)["static_forearm_gauge_selection"]
    rejected = catalog(.05,.001)
    assert rejected["selected"] is None
    check = rejected["options"][0]["tool_com_x_tolerance"]
    assert check["fixed_x_checks_pass"] and check["lower_shortfall_m"] == 0.
    assert check["upper_shortfall_m"] == pytest.approx(.0000498841064)
    assert catalog(.0499,.001)["selected"]["tool_com_x_tolerance"]["passes"]
    assert catalog(.05,0.)["selected"]["tool_com_x_tolerance"]["passes"]
    with pytest.raises(ValueError,match="No eligible static"):
        catalog(.05,.001,export_selected_directory=tmp_path/"failed")
    assert not (tmp_path/"failed").exists()
    with pytest.raises(ValueError,match="half-width"):
        catalog(.05,-.001)


def test_tool_x_tolerance_holding_ratings_span_walls_and_x_and_allow_upgrade():
    from projects.manipulator.payload import screen
    from projects.manipulator.arm import Section
    base = dict(tool_mass_kg=.5,payload_com_m=[.08,.04,.02],
                waypoints={"primary":[0,.5,-1,.2,.5,.3],"extended":[0]*6,"folded":[0,.7,-1.4,0,.7,0]},interior_samples=3,
                tcp_bending_limit=[.1,0,0,.00037],forearm_stress_limit_pa=7e6)
    def catalog(shoulder):
        return screen([10,shoulder,130,15,66,15],20.,1.1,tool_com_m=[.05,0,0],forearm_walls_m=[.0035],
                      forearm_profiles_m=[(.075,.044)],forearm_wall_deviations_m=[(.0035,-.0001,.0001)],
                      tool_com_x_tolerance_m=.001,**base)["static_forearm_gauge_selection"]
    selection = catalog(154.)
    assert selection["selected"] is None
    ratings = selection["options"][0]["tool_com_x_tolerance"]["holding_ratings"]
    assert [name for name,row in ratings.items() if row["deficit_nm"] > 0] == ["j2_shoulder"]
    for name,row in ratings.items():
        independent = screen([10,154,130,15,66,15],20.,1.1,tool_com_m=[row["tool_x_m"],0,0],
                             section_overrides={"forearm":Section(.075,.044,row["wall_m"])},**base)["candidate"]
        witness = next(r for r in independent["joint_requirements"] if r["joint"] == name)
        assert witness["signed_holding_nm"] == row["signed_holding_nm"] and witness["limiting_pose"] == row["pose"]
        assert row["required_nm"] == pytest.approx(1.1*abs(row["signed_holding_nm"]))
    joint = ratings["j2_shoulder"]
    assert joint["stock"] == "maximum" and joint["tool_x_m"] == pytest.approx(.051) and joint["pose"] == "extended"
    assert joint["required_nm"] == pytest.approx(154.00026905778478)
    assert catalog(154.001)["selected"] is not None


def test_workpiece_holding_capacity_over_tool_tolerance_and_wall_endpoints():
    from projects.manipulator.arm import Section
    from projects.manipulator.payload import screen
    kwargs = dict(tool_mass_kg=.5,payload_com_m=[.08,.04,.02],
                  waypoints={"primary":[0,.5,-1,.2,.5,.3],"extended":[0]*6,"folded":[0,.7,-1.4,0,.7,0]},
                  interior_samples=3,tcp_bending_limit=[.1,0,0,.00037],forearm_stress_limit_pa=7e6)
    for shoulder, expected in ((154.,19.99996332051),(155.,20.13628901743)):
        limits = [10,shoulder,130,15,66,15]
        result = screen(limits,20.,1.1,tool_com_m=[.05,0,0],forearm_walls_m=[.0035],
                        forearm_profiles_m=[(.075,.044)],forearm_wall_deviations_m=[(.0035,-.0001,.0001)],
                        tool_com_x_tolerance_m=.001,**kwargs)["static_forearm_gauge_selection"]["options"][0]
        span = result["tool_com_x_tolerance"]["workpiece_holding_interval"]
        assert span["target_passes"] == (shoulder == 155.) and span["maximum_kg"] == pytest.approx(expected)
        w, = span["upper_witnesses"]
        assert (w["stock"],w["joint"],w["pose"]) == ("maximum","j2_shoulder","extended")
        for step,passes in ((-.000001,True),(.000001,False)):
            point = screen(limits,span["maximum_kg"]+step,1.1,tool_com_m=[w["tool_x_m"],0,0],
                           section_overrides={"forearm":Section(.075,.044,w["wall_m"])},**kwargs)
            assert point["candidate"]["target_within_static_limits"] is passes


def test_joint_workpiece_capacity_switches_from_holding_to_bending_or_forearm_stress():
    from projects.manipulator.arm import Section
    from projects.manipulator.payload import screen
    kwargs = dict(tool_mass_kg=.5,payload_com_m=[.08,.04,.02],waypoints={"primary":[0,.5,-1,.2,.5,.3],
                  "extended":[0]*6,"folded":[0,.7,-1.4,0,.7,0]},interior_samples=3,tcp_bending_limit=[.1,0,0,.00037])
    for cap,stress,criterion in ((155.,7e6,"holding_torque"),(170.,7e6,"tcp_bending"),(170.,6.8e6,"root_normal_stress")):
        limits = [10,cap,130,15,66,15]
        extra = dict(forearm_stress_limit_pa=stress,**kwargs)
        catalog = screen(limits,20.,1.1,tool_com_m=[.05,0,0],forearm_walls_m=[.0035],forearm_profiles_m=[(.075,.044)],
                         forearm_wall_deviations_m=[(.0035,-.0001,.0001)],tool_com_x_tolerance_m=.001,**extra)
        r = catalog["static_forearm_gauge_selection"]["options"][0]["tool_com_x_tolerance"]
        result = r["workpiece_static_interval"]
        w = result["upper_witnesses"][0]
        assert result["target_passes"] and w["criterion"] == criterion
        assert result["maximum_kg"] <= r["workpiece_holding_interval"]["maximum_kg"]
        if criterion == "tcp_bending":
            assert result["maximum_kg"] == pytest.approx(20.5289056667) and w["stock"] == "minimum"
        if criterion == "root_normal_stress":
            assert w["corner"]["link"] == "forearm"
        for delta,passes in ((-1e-5,True),(1e-5,False)):
            direct = screen(limits,result["maximum_kg"]+delta,1.1,tool_com_m=[w["tool_x_m"],0,0],
                            section_overrides={"forearm":Section(.075,.044,w["wall_m"])},**extra)["candidate"]
            assert all((direct["target_within_static_limits"],direct["tcp_bending"]["passes"],
                        direct["forearm_root_normal_stress"]["passes"])) == passes


def test_workpiece_mass_tolerance_reselects_and_rejects_failed_export(tmp_path):
    from projects.manipulator.payload import screen
    def catalog(tolerance,**kwargs):
        return screen([10,160,130,15,66,15],20.,1.1,tool_mass_kg=.5,tool_com_m=[.05,0,0],payload_com_m=[.08,.04,.02],
                      waypoints={"primary":[0,.5,-1,.2,.5,.3],"extended":[0]*6,"folded":[0,.7,-1.4,0,.7,0]},
                      interior_samples=3,forearm_walls_m=[.0035],forearm_profiles_m=[(.075,.044)],
                      forearm_wall_deviations_m=[(.0035,-.0001,.0001)],tcp_bending_limit=[.1,0,0,.00037],
                      forearm_stress_limit_pa=7e6,workpiece_mass_tolerance_kg=tolerance,**kwargs)["static_forearm_gauge_selection"]
    within = catalog(.5,tool_com_x_tolerance_m=.001)
    assert within["selected"]["workpiece_mass_tolerance"]["passes"]
    outside = catalog(.6,tool_com_x_tolerance_m=.001)
    assert outside["selected"] is None
    assert outside["options"][0]["workpiece_mass_tolerance"]["upper_shortfall_kg"] == pytest.approx(.07109433329)
    default = catalog(.5)["selected"]
    assert default["tool_com_x_tolerance"]["requested_min_m"] == default["tool_com_x_tolerance"]["requested_max_m"] == .05
    assert default["workpiece_mass_tolerance"] == catalog(.5,tool_com_x_tolerance_m=0.)["selected"]["workpiece_mass_tolerance"]
    with pytest.raises(ValueError,match="No eligible static"):
        catalog(.6,tool_com_x_tolerance_m=.001,export_selected_directory=tmp_path/"failed")
    assert not (tmp_path/"failed").exists()
    with pytest.raises(ValueError,match="half-width"):
        catalog(21.)


def test_required_mass_rectangle_has_independent_pose_and_corner_witnesses():
    from projects.manipulator.arm import Section
    from projects.manipulator.payload import screen
    limits = [10,160,130,15,66,15]
    kwargs = dict(tool_mass_kg=.5,payload_com_m=[.08,.04,.02],waypoints={"primary":[0,.5,-1,.2,.5,.3],
                  "extended":[0]*6,"folded":[0,.7,-1.4,0,.7,0]},interior_samples=3,
                  tcp_bending_limit=[.1,0,0,.00037],forearm_stress_limit_pa=7e6)
    option = screen(limits,20.,1.1,tool_com_m=[.05,0,0],forearm_walls_m=[.0035],forearm_profiles_m=[(.075,.044)],
                    forearm_wall_deviations_m=[(.0035,-.0001,.0001)],tool_com_x_tolerance_m=.001,
                    workpiece_mass_tolerance_kg=.6,**kwargs)["static_forearm_gauge_selection"]["options"][0]
    worst = option["workpiece_mass_tolerance"]["worst_structure"]
    tcp, stress = worst["tcp_bending"],worst["forearm_root_normal_stress"]
    assert tcp["headroom_m"] == pytest.approx(-1.232759026e-6)
    assert stress["headroom_pa"] == pytest.approx(28548.20231)
    assert (tcp["pose"],stress["pose"],stress["corner"]) == ("extended","primary","+y,+z")
    for metric,row in worst.items():
        assert (row["stock"],row["workpiece_kg"]) == ("minimum",20.6)
        direct = screen(limits,row["workpiece_kg"],1.1,tool_com_m=[row["tool_x_m"],0,0],
                        section_overrides={"forearm":Section(.075,.044,row["wall_m"])},**kwargs)["candidate"]
        key = "peak_m" if metric == "tcp_bending" else "peak_pa"
        assert direct[metric][key] == pytest.approx(row[key],rel=1e-12)


def test_stock_holding_ratings_over_actual_workpiece_range():
    from projects.manipulator.arm import Section
    from projects.manipulator.payload import screen
    limits = [10,160,130,15,66,15]
    kwargs = dict(tool_mass_kg=.5, payload_com_m=[.08,.04,.02], waypoints={"primary":[0,.5,-1,.2,.5,.3],
                  "extended":[0]*6,"folded":[0,.7,-1.4,0,.7,0]},interior_samples=3,
                  tcp_bending_limit=[.1,0,0,.00037],forearm_stress_limit_pa=7e6)
    catalog = dict(forearm_walls_m=[.0035],forearm_profiles_m=[(.076,.043)],
                   forearm_wall_deviations_m=[(.0035,-.0001,.0001)],tool_com_x_tolerance_m=.001)
    def option(tolerance):
        return screen(limits,20.,1.1,tool_com_m=[.05,0,0],workpiece_mass_tolerance_kg=tolerance,
                      **catalog,**kwargs)["static_forearm_gauge_selection"]["options"][0]
    row = option(.6)
    ratings = row["workpiece_mass_tolerance"]["holding_ratings"]
    shoulder = ratings["j2_shoulder"]
    assert (shoulder["stock"],shoulder["pose"],shoulder["workpiece_kg"]) == ("maximum","extended",20.6)
    assert shoulder["tool_x_m"] == pytest.approx(.051)
    assert shoulder["required_nm"] == pytest.approx(158.4014935778)
    assert row["tool_com_x_tolerance"]["holding_ratings"]["j2_shoulder"]["required_nm"] == pytest.approx(154.0002690578)
    assert len(ratings) == 6
    for joint, w in ratings.items():
        replay = screen(limits,w["workpiece_kg"],1.1,tool_com_m=[w["tool_x_m"],0,0],
                        section_overrides={"forearm":Section(.076,.043,w["wall_m"])},**kwargs)["candidate"]
        req = next(r for r in replay["joint_requirements"] if r["joint"] == joint)
        assert req["signed_holding_nm"] == pytest.approx(w["signed_holding_nm"])
        assert req["required_nm"] == pytest.approx(w["margin"]*abs(w["signed_holding_nm"]))
        assert w["spare_nm"] == pytest.approx(w["rating_nm"]-req["required_nm"])
    zero = option(0.)
    for joint, r in zero["workpiece_mass_tolerance"]["holding_ratings"].items():
        assert r["required_nm"] == zero["tool_com_x_tolerance"]["holding_ratings"][joint]["required_nm"]
