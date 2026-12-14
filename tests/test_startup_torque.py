"""Independent box subtraction and parallel-axis checks for elbow startup."""
import pytest

from projects.manipulator.arm import Section, build_arm
from projects.manipulator.startup_torque import startup_torque


def test_thinner_forearm_elbow_inertia_matches_hollow_prism_about_root():
    result = startup_torque([0]*6, "j3_elbow", 4., payload_kg=20., ratio=55.,
                            section_overrides={"forearm":Section(.07,.05,.003)})
    length = build_arm().link("forearm").length_m
    def inertia_at_root(width,height):
        mass = 2670*length*height*width
        return mass*(length**2+height**2)/12 + mass*(length/2)**2
    # Outer prism cancels; only the cavity expands between these gauges.
    inertia_delta = inertia_at_root(.05-.008,.07-.008)-inertia_at_root(.05-.006,.07-.006)
    before, after = result["baseline"], result["candidate"]
    assert after["joint_load_inertia_kg_m2"]-before["joint_load_inertia_kg_m2"] == pytest.approx(inertia_delta)
    assert after["motor_reflected_load_inertia_kg_m2"] == pytest.approx(after["joint_load_inertia_kg_m2"]/55**2)
    elbow = after["joints"]["j3_elbow"]
    assert elbow["acceleration_nm"]-before["joints"]["j3_elbow"]["acceleration_nm"] == pytest.approx(4*inertia_delta)
    assert elbow["required_output_nm"] == pytest.approx(94.6260959724)
    assert after["joints"]["j2_shoulder"]["acceleration_nm"] == pytest.approx(19.7976364753)


def test_signed_startup_and_tip_payload_energy():
    q = [0]*6
    joint = "j3_elbow"
    forward = startup_torque(q,joint,4.,payload_kg=20.)["baseline"]
    reverse = startup_torque(q,joint,-4.,payload_kg=20.)["baseline"]
    bare = startup_torque(q,joint,0.)["baseline"]
    arm = build_arm()
    # In the extended pose all distal lengths sum to the radial tip lever arm.
    distal = ["forearm","wrist_roll_body","wrist_pitch_body","tool_flange"]
    radius = sum(arm.link(name).length_m for name in distal)
    assert forward["joint_load_inertia_kg_m2"] - bare["joint_load_inertia_kg_m2"] == pytest.approx(20*radius**2)
    for name, row in forward["joints"].items():
        assert reverse["joints"][name]["acceleration_nm"] == -row["acceleration_nm"]
        assert reverse["joints"][name]["gravity_nm"] == row["gravity_nm"]
        assert bare["joints"][name]["acceleration_nm"] == 0.
    with pytest.raises(ValueError, match="acceleration"):
        startup_torque(q, joint, float("nan"))


def test_startup_bounds_replay_all_six_joint_outputs():
    ratings = [30.,141.,95.,20.,50.,20.]
    options = dict(payload_kg=20., section_overrides={"forearm":Section(.07,.05,.003)})
    run = startup_torque([0]*6, "j3_elbow", 4., limits_nm=ratings, **options)
    for design, accepts_four in (("baseline",False), ("candidate",True)):
        interval = run[design]["acceleration_interval"]
        assert interval["requested_passes"] == accepts_four
        assert interval["upper_limiting_joints"] == ["j2_shoulder"]
        assert interval["lower_limiting_joints"] == ["j3_elbow"]
        for field, step in (("minimum_rad_s2",-1e-5), ("maximum_rad_s2",1e-5)):
            bound = interval[field]
            for alpha, expected in ((bound,True), (bound+step,False)):
                direct = startup_torque([0]*6,"j3_elbow",alpha,**options)[design]["joints"]
                assert all(abs(row["required_output_nm"]) <= cap+1e-10
                           for row,cap in zip(direct.values(),ratings)) == expected


def test_static_overload_can_be_cancelled_only_on_acceleration_coupled_axes():
    from projects.manipulator.startup_torque import _acceleration_interval
    names = ["driven","stationary"]
    cancelled = _acceleration_interval(names,[10.,0.],[-2.,0.],[4.,0.])
    assert cancelled["feasible"] and not cancelled["static_holding_passes"]
    assert (cancelled["minimum_rad_s2"],cancelled["maximum_rad_s2"]) == (3.,7.)
    blocked = _acceleration_interval(names,[10.,1.],[-2.,0.],[4.,0.])
    assert not blocked["feasible"] and blocked["constant_overloads"] == ["stationary"]
    conflict = _acceleration_interval(names,[10.,0.],[-2.,1.],[4.,2.])
    assert not conflict["feasible"] and conflict["lower_limiting_joints"] == ["driven"]
    assert conflict["upper_limiting_joints"] == ["stationary"]
    with pytest.raises(ValueError,match="six finite"):
        startup_torque([0]*6,"j3_elbow",4.,limits_nm=[10]*5)


def test_eccentric_payload_gravity_and_acceleration_match_finite_difference_virtual_work():
    import numpy as np
    from core.assembly import forward_kinematics, gravity_vector

    arm = build_arm()
    q = np.array([0.,.5,-1.,.2,.5,.3])
    local = np.array([.08,.04,.02,1.])
    mass, acceleration = 20., 4.
    ratings = [30.,141.,95.,20.,50.,20.]
    opts = dict(section_overrides={"forearm":Section(.07,.05,.003)}, limits_nm=ratings)
    centered = startup_torque(q,"j3_elbow",acceleration,payload_kg=mass,**opts)
    assert centered == startup_torque(q,"j3_elbow",acceleration,payload_kg=mass,payload_com_m=[0,0,0],**opts)
    loaded = startup_torque(q,"j3_elbow",acceleration,payload_kg=mass,payload_com_m=local[:3],**opts)["candidate"]
    empty = startup_torque(q,"j3_elbow",acceleration,payload_kg=0.,**opts)["candidate"]
    def world(angles):
        return (forward_kinematics(arm,angles).tool @ local)[:3]
    step = 1e-6
    columns = [(world(q+v)-world(q-v))/(2*step) for v in step*np.eye(6)]
    assert loaded["payload_com_world_m"] == pytest.approx(world(q))
    for i, name in enumerate(loaded["joints"]):
        full, bare = loaded["joints"][name], empty["joints"][name]
        assert full["gravity_nm"]-bare["gravity_nm"] == pytest.approx(-mass*(columns[i] @ gravity_vector()),abs=4e-8)
        assert full["acceleration_nm"]-bare["acceleration_nm"] == pytest.approx(
            mass * acceleration * (columns[i] @ columns[2]),abs=2e-8)
    assert centered["candidate"]["acceleration_interval"]["requested_passes"]
    assert not loaded["acceleration_interval"]["requested_passes"]
    with pytest.raises(ValueError,match="tool-local"):
        startup_torque(q,"j3_elbow",acceleration,payload_com_m=(0,float("inf"),0))


def test_inverse_payload_boundary_matches_all_six_direct_outputs():
    q = [0,.5,-1,.2,.5,.3]
    ratings = [30.,141.,95.,20.,50.,20.]
    options = dict(payload_com_m=(.08,.04,.02),section_overrides={"forearm":Section(.07,.05,.003)})
    report = startup_torque(q,"j3_elbow",4.,limits_nm=ratings,payload_kg=20.,**options)
    for design, expected in (("baseline",17.67308514),("candidate",17.68637462)):
        span = report[design]["payload_interval"]
        assert span["minimum_kg"] == 0 and span["maximum_kg"] == pytest.approx(expected)
        assert not span["requested_passes"] and span["upper_limiting_joints"] == ["j3_elbow"]
        for extra, passes in ((0.,True),(1e-6,False)):
            torques = startup_torque(q,"j3_elbow",4.,payload_kg=span["maximum_kg"]+extra,**options)[design]["joints"]
            assert all(abs(row["required_output_nm"]) <= cap+1e-10 for row, cap in zip(torques.values(),ratings)) == passes


def test_offset_payload_can_restore_startup_feasibility_above_positive_lower_mass():
    options = dict(payload_com_m=(-.8,0,0), limits_nm=[300,2,300,300,300,300])
    span = startup_torque([0]*6,"j3_elbow",4.,**options)["baseline"]["payload_interval"]
    assert (span["minimum_kg"],span["maximum_kg"]) == pytest.approx((1.104875379,3.533682149))
    assert span["lower_limiting_joints"] == span["upper_limiting_joints"] == ["j2_shoulder"]
    for mass in (span["minimum_kg"],span["maximum_kg"]):
        direct = startup_torque([0]*6,"j3_elbow",4.,payload_kg=mass,**options)["baseline"]["joints"]
        assert abs(direct["j2_shoulder"]["required_output_nm"]) == pytest.approx(2.)
    from projects.manipulator.startup_torque import _rated_interval
    blocked = _rated_interval(["a"],[3.],[0.],[2.],"kg",nonnegative=True)
    assert not blocked["feasible"] and blocked["constant_overloads"] == ["a"]
    free = _rated_interval(["a"],[1.],[0.],[2.],"kg",nonnegative=True)
    assert free["feasible"] and free["minimum_kg"] == 0 and free["maximum_kg"] is None
    negative = _rated_interval(["a"],[3.],[1.],[2.],"kg",nonnegative=True)
    assert not negative["feasible"] and negative["maximum_kg"] is None


def test_sized_output_ratings_cover_signed_range_with_reserve_and_reject_undersized_axis():
    import math
    from fractions import Fraction

    pose = [0,.5,-1,.2,.5,.3]
    opts = dict(payload_kg=20., payload_com_m=(.08,.04,.02), section_overrides={"forearm":Section(.07,.05,.003)})
    ratings = [30.,141.,95.,20.,50.,20.]
    def sizing(limits):
        return startup_torque(pose,"j3_elbow",4.,**opts,limits_nm=limits,acceleration_range_rad_s2=(-4.,4.),
                              rating_reserve=.1)["candidate"]["output_rating_sizing"]
    report = sizing(ratings)
    assert {j for j,r in report["joints"].items() if not r["passes"]} == {"j2_shoulder","j3_elbow","j5_wrist_pitch"}
    rounded = [max(old,r["minimum_rating_nm"]) for old,r in zip(ratings,report["joints"].values())]
    assert sizing(rounded)["current_ratings_pass"]
    rounded[2] = math.nextafter(rounded[2],0.)
    assert not sizing(rounded)["joints"]["j3_elbow"]["passes"]
    for index, alpha in enumerate((-4.,4.)):
        direct = startup_torque(pose,"j3_elbow",alpha,**opts)["candidate"]["joints"]
        for name,r in report["joints"].items():
            signed = direct[name]["required_output_nm"]
            assert r["signed_endpoint_torques_nm"][index] == pytest.approx(signed)
            assert abs(signed) <= float(Fraction(r["minimum_rating_nm"])*(1-Fraction(.1))) + 1e-12
    assert report["joints"]["j1_base_yaw"]["governing_accelerations_rad_s2"] == [-4.,4.]
    with pytest.raises(ValueError, match="ascending"):
        startup_torque(pose,"j3_elbow",4.,acceleration_range_rad_s2=[2.,-2.])


def test_motor_ratio_sweep_includes_signed_rotor_and_load_torque_at_same_acceleration():
    q = [0,.5,-1,.2,.5,.3]
    joint = "j3_elbow"
    options = dict(payload_kg=20.,payload_com_m=(.08,.04,.02),section_overrides={"forearm":Section(.07,.05,.003)})
    def sweep(rotor):
        return startup_torque(q,joint,4.,**options,acceleration_range_rad_s2=(-4.,4.),rating_reserve=.1,
                              rotor_inertia_kg_m2=rotor,motor_ratios=[100.,35.,55.])["candidate"]["accelerating_motor"]
    result = sweep(.008)
    assert result["lowest_peak_ratios"] == [55.] and sweep(0.)["lowest_peak_ratios"] == [100.]
    driven = {alpha:startup_torque(q,joint,alpha,**options)["candidate"]["joints"][joint]["required_output_nm"]
              for alpha in (-4.,4.)}
    for row in result["candidates"]:
        ratio = row["ratio"]
        for endpoint in row["endpoints"]:
            alpha = endpoint["acceleration_rad_s2"]
            assert endpoint["motor_nm"] == pytest.approx(driven[alpha]/ratio + .008*ratio*alpha)
        assert row["minimum_motor_rating_nm"] == pytest.approx(row["peak_motor_nm"]/.9)
    best = result["candidates"][1]
    assert best["endpoints"][0]["output_nm"] > 0 and best["endpoints"][0]["motor_nm"] < 0
    with pytest.raises(ValueError,match="Motor ratio"):
        startup_torque(q,joint,4.,**options,motor_ratios=[55.],rotor_inertia_kg_m2=-.008)


def test_motor_rating_and_independent_speed_requirement_filter_ratio_candidates():
    import math
    q = [0,.5,-1,.2,.5,.3]
    opts = dict(payload_kg=20., payload_com_m=(.08,.04,.02), section_overrides={"forearm":Section(.07,.05,.003)},
                acceleration_range_rad_s2=(-4.,4.),rating_reserve=.1,rotor_inertia_kg_m2=.008,motor_ratios=[35.,55.,100.])
    def run(**changes):
        return startup_torque(q,"j3_elbow",4.,**(opts|changes))["candidate"]["accelerating_motor"]
    default = run()
    assert "feasible_ratios" not in default
    result = run(motor_rating_nm=4.7,motor_speed_check_rad_s=(2.,100.))
    assert result["feasible_ratios"] == [35.]
    assert [r["failed_checks"] for r in result["candidates"]] == [[],["speed"],["startup_torque","speed"]]
    assert run(motor_rating_nm=4.3,motor_speed_check_rad_s=(2.,100.))["feasible_ratios"] == []
    needed = default["candidates"][1]["minimum_motor_rating_nm"]
    assert run(motor_rating_nm=needed,motor_speed_check_rad_s=(2.,110.))["feasible_ratios"] == [55.]
    assert run(motor_rating_nm=math.nextafter(needed,0.),motor_speed_check_rad_s=(2.,110.))["feasible_ratios"] == []
    assert 55. not in run(motor_speed_check_rad_s=(2.,math.nextafter(110.,0.)))["feasible_ratios"]
    assert run(motor_speed_check_rad_s=(0.,1.))["feasible_ratios"] == [35.,55.,100.]
    with pytest.raises(ValueError,match="Motor speed check"):
        run(motor_speed_check_rad_s=(-1.,100.))


def test_startup_transfer_uses_output_power_direction_and_separate_blocked_factor():
    from projects.manipulator.startup_torque import _startup_motor_ratios

    row = _startup_motor_ratios(10.,1.,[-1.,1.],[2.],.5,0.,transfer=(.8,.6,.25))["candidates"][0]
    braking, driving = row["endpoints"]
    assert braking["transfer_mode"] == "backdriving"
    assert braking["load_at_motor_nm"] == pytest.approx(.6*9./2)
    assert braking["motor_nm"] == pytest.approx(1.7)
    assert driving["transfer_mode"] == "motoring"
    assert driving["motor_nm"] == pytest.approx(11./(2*.8)+1.)
    assert row["holding_at_zero"]["motor_nm"] == row["peak_motor_nm"] == 20.
    assert row["governing_accelerations_rad_s2"] == [0.]
    reverse = _startup_motor_ratios(-10.,1.,[-1.,1.],[2.],.5,0.,transfer=(.8,.6,.25))["candidates"][0]
    assert [v["transfer_mode"] for v in reverse["endpoints"]] == ["motoring","backdriving"]
    assert reverse["peak_motor_nm"] == 20.


def test_startup_transmission_changes_motor_shortlist_for_eccentric_arm():
    opts = dict(payload_kg=20.,payload_com_m=(.08,.04,.02),section_overrides={"forearm":Section(.07,.05,.003)},
                acceleration_range_rad_s2=(-4.,4.),rating_reserve=.1,motor_ratios=[35.,55.,100.],
                rotor_inertia_kg_m2=.008,motor_rating_nm=4.7,motor_speed_check_rad_s=(2.,100.))
    def run(**extra):
        return startup_torque([0,.5,-1,.2,.5,.3],"j3_elbow",4.,**opts,**extra)["candidate"]["accelerating_motor"]
    assert run()["feasible_ratios"] == run(transmission=(1.,1.,1.))["feasible_ratios"] == [35.]
    loss = run(transmission=(.85,.75,.8))
    assert loss["feasible_ratios"] == []
    assert loss["candidates"][0]["minimum_motor_rating_nm"] == pytest.approx(5.24980599)
    with pytest.raises(ValueError,match="Transmission"):
        run(transmission=(0.,.75,.8))


def test_one_limit_upgrade_replays_at_threshold_with_other_limit_unchanged():
    import math
    opts = dict(payload_kg=20.,payload_com_m=(.08,.04,.02),section_overrides={"forearm":Section(.07,.05,.003)},
                acceleration_range_rad_s2=(-4.,4.),rating_reserve=.1,motor_ratios=[35.,55.,100.],
                rotor_inertia_kg_m2=.008,transmission=(.85,.75,.8))
    def run(rating, cap):
        return startup_torque([0,.5,-1,.2,.5,.3],"j3_elbow",4.,motor_rating_nm=rating,
                              motor_speed_check_rad_s=(2.,cap), **opts)["candidate"]["accelerating_motor"]
    before = run(4.7,100.)
    assert before["feasible_ratios"] == []
    paths = before["single_limit_upgrades"]
    torque, speed = paths["motor_rating_nm"]["new_limit"], paths["motor_speed_cap_rad_s"]["new_limit"]
    assert run(torque,100.)["feasible_ratios"] == [35.]
    assert run(4.7,speed)["feasible_ratios"] == [55.]
    assert run(math.nextafter(torque,0.),100.)["feasible_ratios"] == []
    assert run(4.7,math.nextafter(speed,0.))["feasible_ratios"] == []
    impossible = run(1.,1.)["single_limit_upgrades"]
    assert all(v["status"] == "no_single_limit_solution" for v in impossible.values())
    sufficient = run(10.,300.)["single_limit_upgrades"]
    assert all(v["increase"] == 0 and v["feasible_ratios"] == [35.,55.,100.] for v in sufficient.values())


def test_loaded_running_point_includes_eccentric_payload_reactions_and_operating_rating():
    import numpy as np
    from core.assembly import forward_kinematics, position_jacobian, transform_point

    q = np.array([0., .5, -1., .2, .5, .3])
    center = [.08, .04, .02]
    arm = build_arm()
    def reaction(mass, speed, rating):
        return startup_torque(q, "j3_elbow", 4, ratio=55., payload_com_m=center, payload_kg=mass,
                              running_point=(speed, rating), transmission=(.85,.75,.8),
                              rating_reserve=.1)["baseline"]["running_point"]
    full, bare = reaction(20, 2., 2.1), reaction(0, 2., 2.1)
    dt = .0001
    step = np.zeros(6)
    step[2] = 2*dt
    def point(offset):
        return np.asarray(transform_point(forward_kinematics(arm, q+offset).tool, center))
    a = (point(step) - 2*point(0) + point(-step)) / dt**2
    expected = 20 * position_jacobian(arm, q, point_world=point(0)).T @ a
    actual = [r["velocity_load_nm"]-bare["joints"][j]["velocity_load_nm"] for j,r in full["joints"].items()]
    assert actual == pytest.approx(expected, abs=2e-6)
    assert abs(actual[1]) > 1
    assert full["motor_speed_rad_s"] == 110
    assert full["motor_torque_nm"] == pytest.approx(full["joints"]["j3_elbow"]["required_output_nm"]/55/.85)
    assert not full["passes"] and reaction(20, 2., full["minimum_rating_nm"])["passes"]
    reverse = reaction(20, -2., 2.1)
    assert reverse["motor_speed_rad_s"] == -110
    assert reverse["transfer_mode"] == "backdriving"
    assert reverse["motor_torque_nm"] == pytest.approx(reverse["joints"]["j3_elbow"]["required_output_nm"]*.75/55)
    with pytest.raises(ValueError, match="Running point"):
        reaction(20, 0., 2.1)


def test_running_output_ratings_detect_stationary_shoulder_with_passing_elbow_motor():
    import math

    limits = [10., 140., 110., 15., 60., 10.]
    def evaluate(reserve, capacity, available=2.14):
        result = startup_torque([0.,.5,-1.,.2,.5,.3], "j3_elbow", 4., payload_kg=20.,
                                payload_com_m=[.08,.04,.02], ratio=55., rating_reserve=reserve,
                                transmission=(.85,.75,.8), running_point=(2., available), limits_nm=capacity,
                                section_overrides={"forearm":Section(.07,.05,.003)})
        return result["candidate"]["running_point"]

    failed = evaluate(.1, limits)
    assert failed["passes"] and not failed["shaft_and_output_ratings_pass"]
    assert failed["failed_output_joints"] == ["j2_shoulder"]
    for row in failed["joints"].values():
        assert row["gravity_nm"] + row["velocity_load_nm"] == pytest.approx(row["required_output_nm"])
        assert row["minimum_output_rating_nm"] == pytest.approx(abs(row["required_output_nm"])/.9)
    shoulder = failed["joints"]["j2_shoulder"]
    assert shoulder["required_output_nm"] == pytest.approx(129.601848394)
    assert shoulder["output_rating_headroom_nm"] == pytest.approx(-4.0020537712)
    assert evaluate(0., limits)["all_output_ratings_pass"]
    limits[1] = shoulder["minimum_output_rating_nm"]
    assert evaluate(.1, limits)["shaft_and_output_ratings_pass"]
    shaft_fail = evaluate(.1, limits, available=2.)
    assert shaft_fail["all_output_ratings_pass"] and not shaft_fail["shaft_and_output_ratings_pass"]
    limits[1] = math.nextafter(limits[1], 0.)
    assert evaluate(.1, limits)["failed_output_joints"] == ["j2_shoulder"]


def test_running_speed_interval_allows_counterbalance_and_constant_overload():
    from projects.manipulator.startup_torque import _running_speed_interval

    interval = _running_speed_interval(["relieved", "loaded"], [5., 0.], [-1., 1.], [1., 9.], 0.)
    assert interval["minimum_speed_magnitude_rad_s"] == 2
    assert interval["maximum_speed_magnitude_rad_s"] == pytest.approx(6**.5)
    assert interval["lower_limiting_joints"] == interval["upper_limiting_joints"] == ["relieved"]
    constant = _running_speed_interval(["steady"], [-5.], [0.], [4.], 0.)
    assert not constant["feasible"] and constant["constant_overloads"] == ["steady"]
    assert _running_speed_interval(["steady"], [0.], [0.], [0.], 0.)["maximum_speed_magnitude_rad_s"] is None


def test_running_speed_interval_boundary_replays_in_either_direction():
    def evaluate(speed):
        return startup_torque([0,.5,-1,.2,.5,.3], "j3_elbow", 4., payload_kg=20.,
                              payload_com_m=[.08,.04,.02], ratio=55, running_point=(speed,2.14),
                              limits_nm=[10,140,110,15,60,10], rating_reserve=.1,
                              section_overrides={"forearm":Section(.07,.05,.003)})["candidate"]["running_point"]
    interval = evaluate(2.)["output_speed_interval"]
    bound = interval["maximum_speed_magnitude_rad_s"]
    assert bound == pytest.approx(.96856218144)
    assert interval["upper_limiting_joints"] == ["j2_shoulder"]
    assert evaluate(bound)["all_output_ratings_pass"] and evaluate(-bound)["all_output_ratings_pass"]
    assert not evaluate(bound + 1e-7)["all_output_ratings_pass"]


def test_exact_nonrepresentable_squared_speed_preserves_attainable_singleton():
    from fractions import Fraction
    from projects.manipulator.startup_torque import _running_speed_interval

    speed = 1.1
    square = Fraction(speed)**2
    assert Fraction(float(square)) != square
    # Zero allowance forces v² to this exact rational value.
    result = _running_speed_interval(["joint"], [-square], [1.], [0.], 0.)
    assert result["feasible"]
    assert result["minimum_speed_magnitude_rad_s"] == result["maximum_speed_magnitude_rad_s"] == speed


def test_combined_output_motion_matches_inverse_dynamics_plus_payload_path():
    import math
    import numpy as np
    from core.assembly import forward_kinematics, gravity_vector, position_jacobian, transform_point
    from core.materials import get_material
    from physics.dynamics.equations import inverse_dynamics
    from projects.manipulator.arm import starting_sections

    overrides = {"forearm":Section(.07,.05,.003)}
    arm = build_arm(starting_sections() | overrides)
    q = np.array([0., .5, -1., .2, .5, .3])
    com = [.08, .04, .02]
    def evaluate(speed, alpha):
        return startup_torque(q, "j3_elbow", alpha, payload_kg=20., payload_com_m=com,
                              section_overrides=overrides, rating_reserve=.1,
                              limits_nm=[10,145,110,15,65,15], output_speed_rad_s=speed)["candidate"]["output_motion"]
    dq, ddq = np.zeros(6), np.zeros(6)
    dq[2], ddq[2] = 2., 4.
    def center(t):
        return np.asarray(transform_point(forward_kinematics(arm,q+dq*t+.5*ddq*t*t).tool,com))
    dt = .0001
    acc = (center(dt)-2*center(0)+center(-dt))/dt**2
    jac = position_jacobian(arm,q,point_world=center(0))
    reference = inverse_dynamics(arm,q,dq,ddq,get_material(arm.material_id).density_kg_m3) + 20*jac.T@(acc-gravity_vector())
    result = evaluate(2., 4.)
    assert [r["required_output_nm"] for r in result["joints"].values()] == pytest.approx(reference,abs=2e-6)
    assert not result["all_output_ratings_pass"]
    interval = result["acceleration_interval"]
    assert interval["lower_limiting_joints"] == ["j3_elbow"]
    assert interval["upper_limiting_joints"] == ["j2_shoulder"]
    for limit, direction in ((interval["minimum_rad_s2"], -math.inf), (interval["maximum_rad_s2"], math.inf)):
        assert evaluate(-2., limit)["all_output_ratings_pass"]
        assert not evaluate(2., math.nextafter(limit, direction))["all_output_ratings_pass"]
    with pytest.raises(ValueError, match="finite signed joint speed"):
        evaluate(math.inf, 4.)


def test_motion_rectangle_zero_speed_reversal_witness_and_tied_signed_speeds():
    from projects.manipulator.startup_torque import _output_motion_rectangle
    # At both signed endpoints the first joint passes. The interior zero speed fails.
    result = _output_motion_rectangle(["relieved", "loaded"], [10.,0.], [-2.,1.], [1.,0.],
                                      [-2.,2.], [-1.,1.], [9.,4.], 0.)
    relieved, loaded = result["joints"].values()
    assert not result["all_output_ratings_pass"] and relieved["minimum_output_rating_nm"] == 11.
    assert relieved["governing_corners"] == [dict(speed_rad_s=0.,acceleration_rad_s2=1.,output_nm=11.)]
    assert loaded["passes"] and len(loaded["governing_corners"]) == 4
    assert {r["speed_rad_s"] for r in loaded["governing_corners"]} == {-2., 2.}


def test_stock_motion_rectangle_witnesses_replay_and_upgraded_ratings_cover_range():
    kwargs = dict(payload_kg=20., payload_com_m=[.08,.04,.02], rating_reserve=.1,
                  section_overrides={"forearm":Section(.07,.05,.003)})
    q, joint = [0,.5,-1,.2,.5,.3], "j3_elbow"
    def envelope(limits):
        return startup_torque(q,joint,4.,speed_range_rad_s=[-2.,1.], acceleration_range_rad_s2=[-4.,4.],
                              limits_nm=limits, **kwargs)["candidate"]["output_motion_rectangle"]
    result = envelope([10,145,110,15,65,15])
    assert not result["all_output_ratings_pass"]
    rows = result["joints"]
    assert rows["j4_wrist_roll"]["governing_corners"][0]["speed_rad_s"] == 0.
    assert rows["j2_shoulder"]["minimum_output_rating_nm"] == pytest.approx(169.264076245)
    for speed, alpha in {(c["speed_rad_s"],c["acceleration_rad_s2"]) for r in rows.values() for c in r["governing_corners"]}:
        point = startup_torque(q,joint,alpha,output_speed_rad_s=speed,**kwargs)["candidate"]["output_motion"]["joints"]
        for name,row in rows.items():
            for c in row["governing_corners"]:
                if (c["speed_rad_s"],c["acceleration_rad_s2"]) == (speed,alpha):
                    assert point[name]["required_output_nm"] == c["output_nm"]
    assert envelope([10,170,120,15,65,15])["all_output_ratings_pass"]
    with pytest.raises(ValueError, match="rectangle"):
        startup_torque(q,joint,4.,speed_range_rad_s=[2,-2], acceleration_range_rad_s2=[-4,4])


def test_rectangle_payload_limit_replays_at_last_passing_mass():
    import math
    def check(mass):
        return startup_torque([0,.5,-1,.2,.5,.3], "j3_elbow", 4., payload_kg=mass,
                              payload_com_m=[.08,.04,.02], section_overrides={"forearm":Section(.07,.05,.003)},
                              speed_range_rad_s=[-2.,1.], acceleration_range_rad_s2=[-4.,4.],
                              limits_nm=[10,145,110,15,65,15], rating_reserve=.1)["candidate"]["output_motion_rectangle"]
    original = check(20.)
    result = original["payload_interval"]
    maximum = result["maximum_kg"]
    assert not original["all_output_ratings_pass"] and result["minimum_kg"] == 0.
    assert maximum == pytest.approx(17.0711972713)
    assert result["upper_witnesses"] == [dict(joint="j2_shoulder",speed_rad_s=[-2.],acceleration_rad_s2=4.)]
    assert check(maximum)["all_output_ratings_pass"]
    assert not check(math.nextafter(maximum, math.inf))["all_output_ratings_pass"]


def test_rectangle_payload_interval_can_require_counterweight_or_be_empty():
    from projects.manipulator.startup_torque import _rectangle_payload_interval
    def interval(base, per_kg):
        return _rectangle_payload_interval(["joint"], ([base],[0],[0]), ([per_kg],[0],[0]),
                                           [-2,1], [0,0], [1.], 0.)
    balanced = interval(5., -1.)
    assert (balanced["minimum_kg"],balanced["maximum_kg"]) == (4.,6.)
    assert len(balanced["lower_witnesses"]) == len(balanced["upper_witnesses"]) == 2
    assert not interval(5., 0.)["feasible"] and interval(5., 0.)["constant_overloads"]
    assert interval(0., 0.)["maximum_kg"] is None


def test_discrete_pose_capacity_matches_separate_rectangle_replays():
    import math
    poses = {"primary":[0,.5,-1,.2,.5,.3],"extended":[0]*6,"folded":[0,.7,-1.4,0,.7,0]}
    def evaluate(q, mass, additional=None):
        return startup_torque(q, "j3_elbow", 4., payload_kg=mass, payload_com_m=[.08,.04,.02],
                              section_overrides={"forearm":Section(.07,.05,.003)}, speed_range_rad_s=[-2.,1.],
                              acceleration_range_rad_s2=[-4.,4.], limits_nm=[10,145,110,15,65,15],
                              rating_reserve=.1, additional_poses=additional)["candidate"]
    result = evaluate(poses["primary"], 20., {k:v for k,v in poses.items() if k != "primary"})
    common = result["common_pose_payload_interval"]
    assert not common["requested_mass_passes"]
    limit = common["maximum_kg"]
    assert limit == pytest.approx(15.8689880401)
    assert common["upper_witnesses"] == [dict(pose="extended",joint="j2_shoulder",speed_rad_s=[0.],acceleration_rad_s2=4.)]
    assert all(evaluate(q, limit)["output_motion_rectangle"]["all_output_ratings_pass"] for q in poses.values())
    assert not evaluate(poses["extended"],math.nextafter(limit, math.inf))["output_motion_rectangle"]["all_output_ratings_pass"]
    with pytest.raises(ValueError, match="reserved"):
        evaluate(poses["primary"],20.,{"primary":poses["extended"]})


def test_disjoint_pose_payload_intervals_expose_both_conflicting_witnesses():
    from projects.manipulator.startup_torque import _common_pose_capacity
    def interval(low, high):
        return dict(feasible=True,minimum_kg=low, maximum_kg=high,
                    lower_witnesses=[dict(joint="a")],upper_witnesses=[dict(joint="b")])
    result = _common_pose_capacity({"A":interval(2,4),"B":interval(5,None)},3)
    assert not result["feasible"] and result["minimum_kg"] is result["maximum_kg"] is None
    assert result["lower_witnesses"] == [dict(pose="B",joint="a")]
    assert result["upper_witnesses"] == [dict(pose="A",joint="b")]


def test_common_ratings_replay_for_requested_mass_and_witness_poses():
    import math
    joint = "j3_elbow"
    def evaluate(limits):
        return startup_torque([0,.5,-1,.2,.5,.3], joint, 4., payload_kg=20.,payload_com_m=[.08,.04,.02],
                              section_overrides={"forearm":Section(.07,.05,.003)}, speed_range_rad_s=[-2.,1.],
                              acceleration_range_rad_s2=[-4.,4.], limits_nm=limits,rating_reserve=.1,
                              additional_poses={"extended":[0]*6,"folded":[0,.7,-1.4,0,.7,0]})["candidate"]
    original = evaluate([10,145,110,15,65,15])
    sizing = original["common_pose_output_rating_sizing"]
    assert sizing["joints_requiring_upgrade"] == ["j2_shoulder","j3_elbow","j5_wrist_pitch"]
    rows = sizing["joints"]
    assert {corner["pose"] for corner in rows["j5_wrist_pitch"]["governing_corners"]} == {"folded"}
    assert rows["j2_shoulder"]["minimum_output_rating_nm"] == pytest.approx(181.717615699)
    ratings = [row["minimum_output_rating_nm"] for row in rows.values()]
    rerun = evaluate(ratings)
    assert rerun["common_pose_payload_interval"]["requested_mass_passes"]
    assert not rerun["common_pose_output_rating_sizing"]["joints_requiring_upgrade"]
    ratings[4] = math.nextafter(ratings[4],0.)
    below = evaluate(ratings)
    assert not below["common_pose_payload_interval"]["requested_mass_passes"]
    assert below["common_pose_output_rating_sizing"]["joints_requiring_upgrade"] == ["j5_wrist_pitch"]


def test_interpolated_motion_capacity_finds_midpoint_overload():
    q = [0,.6,-1.2,0,.6,0]
    def evaluate(samples):
        return startup_torque(q, "j3_elbow",4.,payload_kg=20.,payload_com_m=[.08,.04,.02],
                              section_overrides={"forearm":Section(.07,.05,.003)},speed_range_rad_s=[-2.,1.],
                              acceleration_range_rad_s2=[-4.,4.],limits_nm=[10,177,130,15,80,15],rating_reserve=.1,
                              additional_poses={"opposite":[-v for v in q]},interior_samples=samples)
    assert evaluate(0)["candidate"]["common_pose_payload_interval"]["requested_mass_passes"]
    report = evaluate(1)
    witness = "segment-1@1/2"
    assert report["interior_sample_locations"][witness] == dict(start_pose="primary",end_pose="opposite",fraction=.5)
    assert report["sampled_poses_rad"][witness] == [0.]*6
    result = report["candidate"]["common_pose_payload_interval"]
    assert not result["requested_mass_passes"] and result["maximum_kg"] == pytest.approx(19.469232234)
    assert result["upper_witnesses"][0]["pose"] == witness
    assert report["candidate"]["common_pose_output_rating_sizing"]["joints_requiring_upgrade"] == ["j2_shoulder"]
    with pytest.raises(ValueError,match="interior samples"):
        evaluate(255)


def test_static_gravity_structure_replays_same_stock_poses_and_eccentric_payload():
    from projects.manipulator.payload import screen

    poses = {"primary":[0,.5,-1,.2,.5,.3],"extended":[0]*6,"folded":[0,.7,-1.4,0,.7,0]}
    limits = [10,182,130,15,66,15]
    overrides = {"forearm":Section(.07,.05,.003)}
    com = [.08,.04,.02]
    kwargs = dict(payload_kg=20.,payload_com_m=com,section_overrides=overrides,rating_reserve=.1,
                  additional_poses={k:v for k,v in poses.items() if k != "primary"},interior_samples=3,
                  acceleration_range_rad_s2=[-4,4],speed_range_rad_s=[-2,1],limits_nm=limits)
    result = startup_torque(poses["primary"],"j3_elbow",4.,gravity_structure=True,**kwargs)
    standalone = screen(limits,20.,waypoints=poses,interior_samples=3,section_overrides=overrides,payload_com_m=com)
    for key in ("baseline","candidate"):
        structure = result[key]["static_gravity_structure"]
        assert structure["beam_peaks"] == standalone[key]["beam_peaks"]
        assert structure["tool_bending"] == standalone[key]["tool_bending"]
        assert set(structure["tool_bending"]["poses"]) == set(result["sampled_poses_rad"])
    candidate = result["candidate"]["static_gravity_structure"]
    assert candidate["beam_peaks"]["forearm"]["root_normal_stress_pa"] == pytest.approx(7.379206e6)
    assert candidate["tool_bending"]["peak_m"] == pytest.approx(.000307413657)
    assert result["candidate"]["common_pose_payload_interval"]["requested_mass_passes"]
    assert "static_gravity_structure" not in startup_torque([0]*6,"j3_elbow",0.)["baseline"]


def test_gravity_limits_gate_stock_independently_and_accept_equality():
    import math
    kwargs = dict(payload_kg=20.,payload_com_m=[.08,.04,.02],section_overrides={"forearm":Section(.07,.05,.003)},
                  acceleration_range_rad_s2=[-4,4],speed_range_rad_s=[-2,1],limits_nm=[10,182,130,15,66,15],
                  rating_reserve=.1,additional_poses={"extended":[0]*6,"folded":[0,.7,-1.4,0,.7,0]},interior_samples=3)
    def evaluate(**limits):
        return startup_torque([0,.5,-1,.2,.5,.3],"j3_elbow",4.,**kwargs,**limits)
    result = evaluate(forearm_stress_limit_pa=7e6,tool_bending_limit_m=.0003)
    assert result["baseline"]["static_gravity_structure"]["supplied_gravity_limits_pass"]
    candidate = result["candidate"]
    assert candidate["common_pose_payload_interval"]["requested_mass_passes"]
    response = candidate["static_gravity_structure"]
    assert not response["supplied_gravity_limits_pass"]
    stress, bend = response["limit_checks"].values()
    assert (stress["pose"],bend["pose"]) == ("primary","extended")
    assert stress["headroom_pa"] == pytest.approx(-379205.9969)
    assert bend["headroom_m"] == pytest.approx(-7.413656796e-6)
    equal = evaluate(forearm_stress_limit_pa=stress["peak_pa"],tool_bending_limit_m=bend["peak_m"])
    assert equal["candidate"]["static_gravity_structure"]["supplied_gravity_limits_pass"]
    only = evaluate(tool_bending_limit_m=math.nextafter(bend["peak_m"],0.))["candidate"]["static_gravity_structure"]
    assert list(only["limit_checks"]) == ["tool_origin_bending"] and not only["supplied_gravity_limits_pass"]
    with pytest.raises(ValueError, match="finite and nonnegative"):
        evaluate(forearm_stress_limit_pa=float("nan"))


def test_forearm_gauge_selection_filters_motion_and_gravity_then_minimizes_mass():
    def select(walls, shoulder=182, stress=7e6):
        return startup_torque([0,.5,-1,.2,.5,.3],"j3_elbow",4.,payload_kg=20.,payload_com_m=[.08,.04,.02],
                              additional_poses={"extended":[0]*6,"folded":[0,.7,-1.4,0,.7,0]},interior_samples=3,
                              acceleration_range_rad_s2=[-4,4],speed_range_rad_s=[-2,1],limits_nm=[10,shoulder,130,15,66,15],
                              rating_reserve=.1,forearm_stress_limit_pa=stress,tool_bending_limit_m=.0003,
                              forearm_walls_m=walls)["forearm_gauge_selection"]
    selection = select([.004,.003,.0035])
    three, middle, four = selection["options"]
    assert selection["selected"] == middle and middle["forearm_mass_kg"] == pytest.approx(.3494498054)
    assert three["output_failures"] == {} and not three["gravity_checks"]["tool_origin_bending"]["passes"]
    assert list(four["output_failures"]) == ["j2_shoulder"]
    assert four["output_failures"]["j2_shoulder"]["governing_corners"][0]["pose"] == "extended"
    assert select([.0035,.004], shoulder=185)["selected"]["wall_m"] == .0035
    assert select([.003,.004])["selected"] is None
    with pytest.raises(ValueError,match="distinct"):
        select([.003,.003])


def test_gauge_deviations_qualify_actual_geometries_and_preserve_nominal_ranking():
    def evaluate(walls, deviations):
        return startup_torque([0,.5,-1,.2,.5,.3],"j3_elbow",4.,payload_kg=20.,payload_com_m=[.08,.04,.02],
                              additional_poses={"extended":[0]*6,"folded":[0,.7,-1.4,0,.7,0]},interior_samples=3,
                              acceleration_range_rad_s2=[-4,4],speed_range_rad_s=[-2,1],limits_nm=[10,182,130,15,66,15],
                              rating_reserve=.1,forearm_stress_limit_pa=7e6,tool_bending_limit_m=.0003,
                              forearm_walls_m=walls,forearm_wall_deviations_m=deviations)["forearm_gauge_selection"]
    narrow = evaluate([.0035,.004],[(.0035,-.0002,.0002),(.004,-.0002,.0002)])
    winner = narrow["selected"]
    assert winner["wall_m"] == .0035 and winner["nominal_eligible"]
    lo, hi = winner["endpoints"].values()
    assert lo["forearm_mass_kg"] < winner["forearm_mass_kg"] < hi["forearm_mass_kg"]
    assert lo["gravity_checks"]["tool_origin_bending"]["peak_m"] == pytest.approx(.00029709547)
    assert not narrow["options"][1]["endpoints"]["maximum"]["eligible"]
    wide = evaluate([.0035],[(.0035,-.0003,.0002)])
    assert wide["selected"] is None and wide["options"][0]["nominal_eligible"]
    failed = wide["options"][0]["endpoints"]["minimum"]
    direct = evaluate([failed["wall_m"]],None)["options"][0]
    assert failed == direct
    assert not failed["gravity_checks"]["tool_origin_bending"]["passes"]
    with pytest.raises(ValueError,match="ordered"):
        evaluate([.0035],[(.0035,.0001,-.0001)])
    with pytest.raises(ValueError,match="positive"):
        evaluate([.0035],[(.0035,-.004,0.)])


def test_selected_gauge_exports_nominal_stock_after_qualification(tmp_path):
    import json
    import xml.etree.ElementTree as ET
    from geometry.cad_export.kernel import find_kernel
    from projects.manipulator.wall_export import audit_stock_inertia
    dest = tmp_path/"selection"
    kwargs = dict(payload_kg=20.,payload_com_m=[.08,.04,.02],additional_poses={"extended":[0]*6,"folded":[0,.7,-1.4,0,.7,0]},
                  interior_samples=3,acceleration_range_rad_s2=[-4,4],speed_range_rad_s=[-2,1],
                  limits_nm=[10,182,130,15,66,15],rating_reserve=.1,forearm_stress_limit_pa=7e6,
                  tool_bending_limit_m=.0003,export_selected_directory=dest)
    q = [0,.5,-1,.2,.5,.3]
    with pytest.raises(ValueError,match="No eligible"):
        startup_torque(q,"j3_elbow",4.,forearm_walls_m=[.003,.004],**kwargs)
    assert not dest.exists()
    if find_kernel() is None:
        pytest.skip("STEP round-trip needs an optional CAD kernel")
    result = startup_torque(q,"j3_elbow",4.,forearm_walls_m=[.0035,.004],
                            forearm_wall_deviations_m=[(.0035,-.0002,.0002)],**kwargs)
    selected = result["forearm_gauge_selection"]["selected"]
    manifest = json.loads((dest/"manifest.json").read_text())
    assert manifest["motion_gauge_qualification"]["gauge"] == selected
    assert manifest["nominal_sections_m"]["forearm"]["wall_thickness_m"] == .0035
    assert len(manifest["motion_gauge_qualification"]["poses_rad"]) == 9
    measured = audit_stock_inertia(dest)["parts"]["forearm"]
    assert measured["mass_kg"] == pytest.approx(selected["forearm_mass_kg"],rel=1e-10)
    mass = ET.parse(dest/"arm.urdf").find("./link[@name='forearm']/inertial/mass")
    assert float(mass.get("value")) == pytest.approx(measured["mass_kg"],rel=1e-10)
    kinematics = audit_stock_inertia(dest)["tool_kinematics"]
    assert kinematics == manifest["tool_kinematics"]
    assert kinematics["pose_count"] == 9 and kinematics["max_position_error_m"] < 1e-12
    assert kinematics["max_orientation_error_rad"] < 1e-12
    urdf_path = dest/"arm.urdf"
    original = urdf_path.read_bytes()
    for joint, field, vector in (("j3_elbow","xyz","0.1 0 0"), ("tool_fixed","rpy","0 0 .001")):
        altered = ET.fromstring(original)
        altered.find(f"./joint[@name='{joint}']/origin").set(field,vector)
        ET.ElementTree(altered).write(urdf_path)
        with pytest.raises(ValueError, match="URDF tool kinematics mismatch"):
            audit_stock_inertia(dest)
    urdf_path.write_bytes(original)
    manifest["motion_gauge_qualification"]["gauge"]["wall_m"] = .003
    (dest/"manifest.json").write_text(json.dumps(manifest))
    with pytest.raises(ValueError,match="audited stock"):
        audit_stock_inertia(dest)


def test_rigid_tcp_bending_combines_vectors_and_gates_real_wall_stock():
    import numpy as np
    from projects.manipulator.startup_torque import _tcp_bending_check
    # Rotation cancels the origin displacement exactly at x=0.1 m.
    sample = {"one":dict(displacement_tool_m=[0,-.0001,0],rotation_tool_rad=[0,0,.001],magnitude_m=.0001)}
    assert _tcp_bending_check(sample,np.array([.1,0,0]),0.)["passes"]
    assert _tcp_bending_check(sample,np.zeros(3),.0001)["passes"]
    def design(limit):
        return startup_torque([0,.5,-1,.2,.5,.3],"j3_elbow",4.,payload_kg=20.,payload_com_m=[.08,.04,.02],
                              additional_poses={"extended":[0]*6,"folded":[0,.7,-1.4,0,.7,0]},interior_samples=3,
                              acceleration_range_rad_s2=[-4,4],speed_range_rad_s=[-2,1],limits_nm=[10,182,130,15,66,15],
                              rating_reserve=.1,forearm_walls_m=[.0035],tcp_bending_limit=[.1,0,0,limit])
    option = design(.00037)["forearm_gauge_selection"]["selected"]
    row = option["gravity_checks"]["tcp_bending"]
    assert row["pose"] == "extended" and row["peak_m"] == pytest.approx(.00036094132728)
    assert design(.00035)["forearm_gauge_selection"]["selected"] is None
    with pytest.raises(ValueError,match="TCP bending"):
        design(-1.)


def test_probe_length_intersection_handles_cancellation_and_disjoint_pose_intervals():
    import numpy as np
    from projects.manipulator.startup_torque import _probe_length_interval
    axis = np.array([1.,0.,0.])
    def bend(y, theta):
        return dict(displacement_tool_m=[0,y,0],rotation_tool_rad=[0,0,theta])
    poses = {"A":bend(-.003,.01), "B":bend(-.004,.01)}
    result = _probe_length_interval(poses,axis,.001)
    assert (result["minimum_m"],result["maximum_m"]) == pytest.approx((.3,.4))
    assert (result["lower_pose"],result["upper_pose"]) == ("B","A")
    assert not _probe_length_interval(poses,axis,.0001)["feasible"]
    assert _probe_length_interval({"A":bend(0,0)},axis,0)["maximum_m"] is None
    assert _probe_length_interval({"A":bend(1,0)},axis,.5)["infeasible_pose"] == "A"


def test_nominal_probe_length_boundary_replays_through_fixed_working_point():
    def case(length):
        return startup_torque([0,.5,-1,.2,.5,.3],"j3_elbow",4.,payload_kg=20.,payload_com_m=[.08,.04,.02],
                              additional_poses={"extended":[0]*6,"folded":[0,.7,-1.4,0,.7,0]},interior_samples=3,
                              acceleration_range_rad_s2=[-4,4],speed_range_rad_s=[-2,1],limits_nm=[10,182,130,15,66,15],
                              rating_reserve=.1,forearm_walls_m=[.0035],probe_length_limit=[2,0,0,.00037],
                              tcp_bending_limit=[length,0,0,.00037])["forearm_gauge_selection"]["options"][0]
    row = case(.1)
    bound = row["probe_length_interval"]["maximum_m"]
    assert bound == pytest.approx(.112992746926)
    assert row["probe_length_interval"]["upper_pose"] == "extended"
    assert case(bound-1e-8)["eligible"] and not case(bound+1e-8)["eligible"]


def test_common_probe_interval_preserves_conflicts_empty_and_unbounded():
    from projects.manipulator.startup_torque import _common_probe_length
    def stock(wall, lo, hi):
        return dict(wall_m=wall,probe_length_interval=dict(feasible=True,minimum_m=lo,maximum_m=hi,
                    lower_pose="A" if lo else None,upper_pose="B" if hi is not None else None))
    option = stock(.0035,0,None)
    assert _common_probe_length(option)["maximum_m"] is None and _common_probe_length(option)["feasible"]
    option["endpoints"] = {"minimum":stock(.0034,0,.1), "maximum":stock(.0036,.15,None)}
    result = _common_probe_length(option)
    assert not result["feasible"] and result["maximum_m"] is None
    assert result["upper_witnesses"][0]["stock"] == "minimum"
    assert result["lower_witnesses"][0]["bound_m"] == .15
    option["endpoints"]["minimum"]["probe_length_interval"] = dict(feasible=False,infeasible_pose="sideways")
    result = _common_probe_length(option)
    assert result["empty_stock"][0]["interval"]["infeasible_pose"] == "sideways"


def test_common_probe_length_for_specified_35mm_stock_endpoints_replays():
    def evaluate(length):
        result = startup_torque([0,.5,-1,.2,.5,.3],"j3_elbow",4.,payload_kg=20.,payload_com_m=[.08,.04,.02],
                                additional_poses={"extended":[0]*6,"folded":[0,.7,-1.4,0,.7,0]},interior_samples=3,
                                acceleration_range_rad_s2=[-4,4],speed_range_rad_s=[-2,1],limits_nm=[10,182,130,15,66,15],
                                rating_reserve=.1,forearm_walls_m=[.0035],forearm_wall_deviations_m=[(.0035,-.0001,.0001)],
                                probe_length_limit=[1,0,0,.00037],tcp_bending_limit=[length,0,0,.00037])
        return result["forearm_gauge_selection"]["options"][0]
    short = evaluate(.10756)
    common = short["common_probe_length_interval"]
    assert short["eligible"] and common["maximum_m"] == pytest.approx(.107569848069)
    witness, = common["upper_witnesses"]
    assert witness["pose"] == "extended" and witness["wall_m"] == pytest.approx(.0034)
    long = evaluate(.10758)
    assert long["nominal_eligible"] and not long["endpoints"]["minimum"]["eligible"]


def test_separate_point_tool_and_workpiece_startup_witness():
    case = dict(section_overrides={"forearm":Section(.076,.043,.0036)},limits_nm=[10,160,130,15,66,15],
                acceleration_range_rad_s2=(-4,4),rating_reserve=1/11)
    def evaluate(payload, center, tool=0., tool_center=(0,0,0)):
        return startup_torque([0]*6,"j3_elbow",4.,payload_kg=payload,payload_com_m=center,
                              tool_mass_kg=tool,tool_com_m=tool_center,**case)["candidate"]
    both = evaluate(20.6,(.08,.04,.02),.5,(.051,0,0))
    payload = evaluate(20.6,(.08,.04,.02))
    tool = evaluate(.5,(.051,0,0))
    bare = evaluate(0.,(0,0,0))
    for j, row in both["joints"].items():
        for component in ("gravity_nm","acceleration_nm"):
            assert row[component] == pytest.approx(payload["joints"][j][component]+tool["joints"][j][component]
                                                    -bare["joints"][j][component], abs=1e-11)
    shoulder = both["output_rating_sizing"]["joints"]["j2_shoulder"]
    assert shoulder["signed_endpoint_torques_nm"] == pytest.approx([115.7187401302,172.2839754658])
    assert 1.1*shoulder["signed_endpoint_torques_nm"][0] < 160
    assert shoulder["minimum_rating_nm"] == pytest.approx(189.5123730123)
    assert shoulder["governing_accelerations_rad_s2"] == [4]
    assert not shoulder["passes"]
    with pytest.raises(ValueError,match="tool mass"):
        evaluate(20.,(0,0,0),-.5)


def test_nine_pose_reserved_startup_acceleration_and_rating_replay():
    kwargs = dict(payload_kg=20.6,payload_com_m=(.08,.04,.02),tool_mass_kg=.5,tool_com_m=(.051,0,0),
                  section_overrides={"forearm":Section(.076,.043,.0036)},acceleration_range_rad_s2=(-4,4),
                  speed_range_rad_s=(0,0),rating_reserve=1/11,additional_poses={"extended":[0]*6,"folded":[0,.7,-1.4,0,.7,0]},
                  interior_samples=3)
    ratings = [10,160,130,15,66,15]
    arm = startup_torque([0,.5,-1,.2,.5,.3],"j3_elbow",4,limits_nm=ratings,**kwargs)
    interval = arm["candidate"]["common_startup_acceleration_interval"]
    assert len(arm["sampled_poses_rad"]) == 9
    assert interval["lower_witnesses"] == interval["upper_witnesses"] == [{"pose":"extended","joint":"j2_shoulder"}]
    assert not interval["requested_range_passes"]
    for side, expected, outward in (("minimum_rad_s2",-40.9376397408,-1e-6),("maximum_rad_s2",.205523784768,1e-6)):
        bound = interval[side]
        assert bound == pytest.approx(expected)
        for delta,passes in ((-outward,True),(outward,False)):
            local = {k:v for k,v in kwargs.items() if k not in ("additional_poses","interior_samples","speed_range_rad_s")}
            case = startup_torque([0]*6,"j3_elbow",bound+delta,output_speed_rad_s=0.,limits_nm=ratings,**local)
            assert case["candidate"]["output_motion"]["all_output_ratings_pass"] is passes
    again = startup_torque([0,.5,-1,.2,.5,.3],"j3_elbow",4,limits_nm=[10,190,135,15,66,15],**kwargs)
    assert again["candidate"]["common_startup_acceleration_interval"]["requested_range_passes"]


def test_common_motion_acceleration_uses_nearest_signed_speed_and_pose_witnesses():
    from fractions import Fraction
    from projects.manipulator.startup_torque import _common_acceleration
    # For tau = v² + alpha, cap 10 and v in [-3,-2], alpha in [-14,1].
    rows = [("a","joint",Fraction(0),Fraction(1),Fraction(1),Fraction(10))]
    span = _common_acceleration(rows,(-3.,-2.),(-14.,1.),0.,include_speed=True)
    assert (span["minimum_rad_s2"],span["maximum_rad_s2"]) == (-14.,1.)
    assert span["lower_witnesses"][0]["speeds_rad_s"] == [-2.]
    assert span["upper_witnesses"][0]["speeds_rad_s"] == [-3.]
    assert span["requested_range_passes"]
    symmetric = _common_acceleration(rows,(-3.,3.),(-14.,1.),0.,include_speed=True)
    assert symmetric["lower_witnesses"][0]["speeds_rad_s"] == [0.]
    assert symmetric["upper_witnesses"][0]["speeds_rad_s"] == [-3.,3.]


def test_moving_elbow_nine_pose_acceleration_replays_both_bounds():
    ratings = [10,190,135,15,66,15]
    kwargs = dict(payload_kg=20.6,payload_com_m=(.08,.04,.02),tool_mass_kg=.5,tool_com_m=(.051,0,0),
                  section_overrides={"forearm":Section(.076,.043,.0036)},acceleration_range_rad_s2=(-4,4),
                  rating_reserve=1/11,limits_nm=ratings)
    run = startup_torque([0,.5,-1,.2,.5,.3],"j3_elbow",4,speed_range_rad_s=(-2,1),
                         additional_poses={"extended":[0]*6,"folded":[0,.7,-1.4,0,.7,0]},interior_samples=3,**kwargs)
    interval = run["candidate"]["common_motion_acceleration_interval"]
    assert not interval["requested_range_passes"]
    assert run["candidate"]["common_startup_acceleration_interval"]["requested_range_passes"]
    for side,edge,sign,pose,joint in (("lower",-43.4594418243,-1,"primary","j4_wrist_roll"),
                                      ("upper",2.99095499271,1,"folded","j5_wrist_pitch")):
        bound = interval["minimum_rad_s2" if side == "lower" else "maximum_rad_s2"]
        assert bound == pytest.approx(edge)
        assert interval[side+"_witnesses"] == [dict(pose=pose,joint=joint,speeds_rad_s=[-2.])]
        for delta,passes in ((-sign*1e-6, True),(sign*1e-6, False)):
            direct = startup_torque(run["sampled_poses_rad"][pose],"j3_elbow",bound+delta,
                                    output_speed_rad_s=-2.,**kwargs)["candidate"]["output_motion"]
            assert direct["all_output_ratings_pass"] is passes


def test_shared_speed_range_with_positive_floor_and_constant_overload():
    from fractions import Fraction as F
    from projects.manipulator.startup_torque import _common_speed
    rows = [("a","one",F(10),F(-1),F(1),F(5))]
    # At both acceleration extrema (-1,+1), |10-v²+alpha| <= 5 needs 6 <= v² <= 14.
    span = _common_speed(rows,(-1.,1.),(-3.,-2.5),0.)
    assert span["minimum_speed_magnitude_rad_s"] == pytest.approx(6**.5)
    assert span["maximum_speed_magnitude_rad_s"] == pytest.approx(14**.5)
    assert span["requested_range_passes"]
    assert not _common_speed(rows,(-1.,1.),(-3.,3.),0.)["requested_range_passes"]
    blocked = _common_speed(rows+[("b","two",F(7),F(0),F(0),F(5))],(-1.,1.),(0.,1.),0.)
    assert not blocked["feasible"] and len(blocked["constant_overloads"]) == 2


@pytest.mark.parametrize("wrist,ceiling,pose,passes", [(66.,.47944309833,"extended",False),(69.,2.15686142708,"folded",True)])
def test_nine_pose_workpiece_speed_capacity(wrist,ceiling,pose,passes):
    import math
    kwargs = dict(payload_kg=20.6,payload_com_m=(.08,.04,.02),tool_mass_kg=.5,tool_com_m=(.051,0,0),
                  section_overrides={"forearm":Section(.076,.043,.0036)},acceleration_range_rad_s2=(-4,4),
                  rating_reserve=1/11,limits_nm=[10,190,135,15,wrist,15])
    run = startup_torque([0,.5,-1,.2,.5,.3],"j3_elbow",4,speed_range_rad_s=(-2,1),
                         additional_poses={"extended":[0]*6,"folded":[0,.7,-1.4,0,.7,0]},interior_samples=3,**kwargs)
    interval = run["candidate"]["common_motion_speed_interval"]
    assert interval["requested_range_passes"] is passes
    speed = interval["maximum_speed_magnitude_rad_s"]
    assert speed == pytest.approx(ceiling)
    assert interval["upper_witnesses"] == [dict(pose=pose,joint="j5_wrist_pitch",acceleration_rad_s2=4.)]
    for v,ok in ((speed,True),(math.nextafter(speed,math.inf),False)):
        result = startup_torque(run["sampled_poses_rad"][pose],"j3_elbow",4,output_speed_rad_s=-v,**kwargs)
        assert result["candidate"]["output_motion"]["all_output_ratings_pass"] is ok


def test_motor_rectangle_distinguishes_signed_speed_holding_and_rotor():
    from fractions import Fraction as F
    from projects.manipulator.startup_torque import _common_motor_peaks
    rows = [("a","elbow",F(10),F(0),F(2),F(100))]
    def case(speeds,alphas,holding=.85):
        return _common_motor_peaks(rows,"elbow",speeds,alphas,[2.],.1,0.,(.8,.5,holding))["candidates"][0]
    driving = case((1.,2.),(1.,1.))
    braking = case((-2.,-1.),(1.,1.))
    assert driving["peak_motor_nm"] == pytest.approx(12/(2*.8)+.2)
    assert braking["peak_motor_nm"] == pytest.approx(12*.5/2+.2)
    assert braking["torque_witness"]["transfer_mode"] == "backdriving"
    blocked = case((-2.,1.),(-1.,1.),holding=.2)
    assert blocked["peak_motor_nm"] == 25.
    assert blocked["torque_witness"]["transfer_mode"] == "holding"
    assert blocked["torque_witness"]["joint_speed_rad_s"] == blocked["torque_witness"]["acceleration_rad_s2"] == 0.


def test_nine_pose_elbow_ratio_tradeoff_with_separate_point_loads():
    run = startup_torque([0,.5,-1,.2,.5,.3],"j3_elbow",4.,payload_kg=20.6,payload_com_m=(.08,.04,.02),
                         tool_mass_kg=.5,tool_com_m=(.051,0,0),section_overrides={"forearm":Section(.076,.043,.0036)},
                         acceleration_range_rad_s2=(-4,4),speed_range_rad_s=(-2,1),rating_reserve=1/11,
                         limits_nm=[10,190,135,15,69,15],additional_poses={"extended":[0]*6,"folded":[0,.7,-1.4,0,.7,0]},
                         interior_samples=3,motor_ratios=[40.,60.],rotor_inertia_kg_m2=.0005,transmission=(.9,.8,.85))
    for row in run["candidate"]["common_motion_motor_sizing"]["candidates"]:
        ratio = row["ratio"]
        actual = 122.31460937667758/(ratio*.9)+.0005*ratio*4
        assert row["peak_motor_nm"] == pytest.approx(actual)
        assert row["minimum_motor_rating_nm"] == pytest.approx(actual*1.1)
        assert row["peak_speed_magnitude_rad_s"] == 2*ratio
        assert row["peak_speed_joint_speeds_rad_s"] == [-2.]
        assert row["torque_witness"]["pose"] == "extended"


def test_paired_shaft_curve_ratio_verdicts_and_domain():
    from fractions import Fraction as F
    import numpy as np
    from projects.manipulator.startup_torque import _common_motor_peaks
    curve = np.array([(0,3.5),(50,3.2),(100,2.4),(120,1.8)])
    rows = [("extended","elbow",F(102.06865062414249),F(0),F(20.245958752535085)/4,F(130))]
    result = _common_motor_peaks(rows,"elbow",(-2.,1.),(-4.,4.),[40.,50.,60.,61.],.0005,1/11,(.9,.8,.85),curve)
    assert result["ratios_within_curve"] == [50.]
    checks = [r["shaft_curve_check"] for r in result["candidates"]]
    for row,spare,speed,mode in zip(checks[:3],[-.565390842,.100087326,-.125947604],[40.,50.,-120.],
                                    ["motoring","motoring","backdriving"],strict=True):
        assert row["spare_nm"] == pytest.approx(spare)
        assert row["shaft_speed_rad_s"] == speed and row["transfer_mode"] == mode
    assert checks[3]["status"] == "outside_speed_range" and checks[3]["available_nm"] is None
    blocked = _common_motor_peaks(rows,"elbow",(-.1,.1),(-1.,1.),[50.],0.,0.,(.9,.8,.1),curve)
    assert blocked["candidates"][0]["shaft_curve_check"]["transfer_mode"] == "holding"
    with pytest.raises(ValueError, match="nonincreasing"):
        startup_torque([0]*6,"j3_elbow",1.,limits_nm=[100]*6,motor_ratios=[50],rotor_inertia_kg_m2=0.,
                       additional_poses={"other":[0]*6},speed_range_rad_s=(-1.,1.),acceleration_range_rad_s2=(-1.,1.),
                       shaft_curve=[(0,1),(50,2)])


def test_shaft_curve_combination_ranking_separates_output_and_drive_failures():
    kwargs = dict(payload_kg=20.6,payload_com_m=(.08,.04,.02),tool_mass_kg=.5,tool_com_m=(.051,0,0),
                  section_overrides={"forearm":Section(.076,.043,.0036)},acceleration_range_rad_s2=(-4,4),
                  speed_range_rad_s=(-2,1),rating_reserve=1/11,additional_poses={"extended":[0]*6,"folded":[0,.7,-1.4,0,.7,0]},
                  interior_samples=3,rotor_inertia_kg_m2=.0005,transmission=(.9,.8,.85),
                  shaft_curve=[(0,3.5),(50,3.2),(100,2.4),(120,1.8)])
    def choices(cap,ratios):
        run = startup_torque([0,.5,-1,.2,.5,.3],"j3_elbow",4.,motor_ratios=ratios,
                             limits_nm=[10,190,135,15,cap,15],**kwargs)
        return run["candidate"]["common_motion_motor_sizing"]
    full = choices(69,list(range(40,61)))
    ranking = full["combined_selection"]
    assert ranking["passes"] and ranking["highest_headroom_ratios"] == [51.]
    assert [r["ratio"] for r in ranking["ranked_eligible"]] == [51,50,52,53,54,49,55]
    assert ranking["ranked_eligible"][0]["worst_torque_headroom_nm"] == pytest.approx(.117273406834)
    failed = choices(66,[50,51])
    assert failed["ratios_within_curve"] == [50,51]
    assert not any(r["combination_passes"] for r in failed["candidates"])
    assert failed["combined_selection"]["joints_requiring_upgrade"] == ["j5_wrist_pitch"]
    assert failed["combined_selection"]["ranked_eligible"] == []
    no_curve_match = choices(69,[40,60])["combined_selection"]
    assert no_curve_match["all_joint_outputs_pass"] and not no_curve_match["passes"]
    assert no_curve_match["highest_headroom_ratios"] == []


def test_motor_braking_curve_uses_net_shaft_power_and_own_domain():
    import numpy as np
    from fractions import Fraction as F
    from projects.manipulator.startup_torque import _common_motor_peaks
    rows=[("p","elbow",F(1),F(0),F(0),F(10))]
    primary=np.array([(0.,4.),(4.,3.)])
    brake=np.array([(0.,.2),(1.,.15)])
    def check(speed,alpha):
        result=_common_motor_peaks(rows,"elbow",speed,alpha,[2.],1.,0.,(.8,.5,.8),primary,brake)
        return result["candidates"][0]["shaft_curve_check"]
    # Positive load torque drives the transmission. Rotor deceleration reverses net motor torque.
    rotor_brakes=check((.5,.5),(-1.,1.))
    assert rotor_brakes["transfer_mode"] == "motoring" and rotor_brakes["rating_curve"] == "braking"
    assert rotor_brakes["motor_nm"] < 0 and not rotor_brakes["passes"]
    beyond=check((.5,1.),(-1.,-1.))
    assert beyond["status"]=="outside_speed_range" and beyond["available_nm"] is None
    # Braking curve has a smaller speed domain, which does not constrain positive motor power.
    assert check((1.,1.),(1.,1.))["passes"]
    stationary=check((0.,0.),(0.,0.))
    assert stationary["motor_power_mode"]=="stationary" and stationary["rating_curve"]=="primary"
    assert stationary["passes"]


def test_engineering_case_braking_derating_changes_best_ratio():
    run=startup_torque([0,.5,-1,.2,.5,.3],"j3_elbow",4.,payload_kg=20.6,payload_com_m=(.08,.04,.02),
        tool_mass_kg=.5,tool_com_m=(.051,0,0),section_overrides={"forearm":Section(.076,.043,.0036)},
        acceleration_range_rad_s2=(-4,4),speed_range_rad_s=(-2,1),rating_reserve=1/11,
        limits_nm=[10,190,135,15,69,15],additional_poses={"extended":[0]*6,"folded":[0,.7,-1.4,0,.7,0]},
        interior_samples=3,motor_ratios=list(range(40,61)),rotor_inertia_kg_m2=.0005,transmission=(.9,.8,.85),
        shaft_curve=[(0,3.5),(50,3.2),(100,2.4),(120,1.8)],shaft_braking_curve=[(0,3.325),(50,3.04),(100,2.28),(120,1.71)])
    motor=run["candidate"]["common_motion_motor_sizing"]
    assert motor["ratios_within_curve"] == [49,50,51]
    assert motor["combined_selection"]["highest_headroom_ratios"] == [50]
    assert motor["combined_selection"]["ranked_eligible"][0]["worst_torque_headroom_nm"] == pytest.approx(.017262875)


def test_fractional_braking_reduction_status_and_independent_primary_failure():
    from fractions import Fraction as F
    import numpy as np
    from projects.manipulator.startup_torque import _common_motor_peaks
    rows=[("p","elbow",F(4),F(0),F(0),F(100))]
    def evaluate(speeds, brake, primary_rating=10.):
        result = _common_motor_peaks(rows,"elbow",speeds,(0.,0.),[1.],0.,0.,None,
                                     np.array([(0.,primary_rating),(5.,primary_rating)]),
                                     np.array(brake,dtype=float))
        return result["candidates"][0]
    brake = [(0,8),(4,5)]
    option=evaluate((-4,1),brake,primary_rating=3.)
    diagnostic=option["braking_derating"]
    assert diagnostic["status"]=="braking_covered"
    fraction=diagnostic["maximum_additional_reduction_fraction"]
    assert fraction == pytest.approx(.2) and F(fraction)<=F(1,5)
    assert diagnostic["limiting_point"]["shaft_speed_rad_s"] == -4.
    assert not diagnostic["primary_curve_passes"] and not option["shaft_curve_check"]["passes"]
    for delta,passes in ((-1e-6,True),(1e-6,False)):
        replay=evaluate((-4,1),[(v,t*(1-fraction-delta)) for v,t in brake])
        assert replay["shaft_curve_check"]["passes"] == passes
    for speeds,points,status in (((1,4),brake,"no_braking"),((-5,-1),brake,"missing_speed_coverage"),
                                 ((-4,1),[(0,3),(4,0)],"already_insufficient"),
                                 ((-4,1),[(0,3),(4,2)],"already_insufficient")):
        record=evaluate(speeds,points)["braking_derating"]
        assert record["status"]==status and record["maximum_additional_reduction_fraction"] is None
    assert evaluate((-4,1),[(0,4),(4,4)])["braking_derating"]["maximum_additional_reduction_fraction"]==0.


def test_peak_absorbed_shaft_power_has_signed_witness_and_inclusive_limit():
    from fractions import Fraction as F
    from projects.manipulator.startup_torque import _common_motor_peaks
    rows=[("p","axis",F(4),F(0),F(1),F(100))]
    def case(speeds,limit,reserve):
        return _common_motor_peaks(rows,"axis",speeds,(1.,1.),[2],.25,reserve,(.8,.5,.75),
                                   braking_power_limit_w=limit)["candidates"][0]["shaft_braking_power"]
    # Backdriven load gives 5*.5/2; rotor contributes .25*2. Shaft speed = -6.
    power=case((-3,1),10.5,.5)
    assert power["peak_w"] == 10.5 and power["passes"] and power["spare_w"] == 0.
    assert power["witness"]["signed_power_w"] == -10.5
    assert power["witness"]["motor_nm"] == 1.75
    assert not case((-3,1),10.49,0.)["passes"]
    motoring=case((0,1),0.,0.)
    assert motoring["passes"] and not motoring["braking_observed"] and motoring["witness"] is None


def test_absorption_cap_reselects_curve_eligible_ratio():
    run=startup_torque([0,.5,-1,.2,.5,.3],"j3_elbow",4.,payload_kg=20.6,payload_com_m=(.08,.04,.02),
        tool_mass_kg=.5,tool_com_m=(.051,0,0),section_overrides={"forearm":Section(.076,.043,.0036)},
        acceleration_range_rad_s2=(-4,4),speed_range_rad_s=(-2,1),rating_reserve=1/11,
        limits_nm=[10,190,135,15,69,15],additional_poses={"extended":[0]*6,"folded":[0,.7,-1.4,0,.7,0]},
        interior_samples=3,motor_ratios=list(range(40,61)),rotor_inertia_kg_m2=.0005,transmission=(.9,.8,.85),
        shaft_curve=[(0,3.5),(50,3.2),(100,2.4),(120,1.8)],shaft_braking_curve=[(0,3.325),(50,3.04),(100,2.28),(120,1.71)],
        braking_power_limit_w=205.5)
    motor=run["candidate"]["common_motion_motor_sizing"]
    assert motor["ratios_within_curve"] == [49,50,51]
    assert [r["ratio"] for r in motor["combined_selection"]["ranked_eligible"]] == [49]
    selected=next(r for r in motor["candidates"] if r["ratio"]==49)
    assert selected["shaft_braking_power"]["peak_w"] == pytest.approx(205.307375003)
    assert selected["shaft_braking_power"]["witness"]["pose"] == "extended"


def test_power_only_speed_window_and_immediate_outward_replay():
    from fractions import Fraction as F
    import math
    from projects.manipulator.startup_torque import _common_motor_peaks
    rows=[("positive","axis",F(3),F(0),F(1),F(100)),("negative","axis",F(-5),F(0),F(1),F(100))]
    def report(speeds,cap,load=rows):
        return _common_motor_peaks(load,"axis",speeds,(-1.,1.),[2.],.25,0.,None,
                                   braking_power_limit_w=cap)["candidates"][0]["shaft_braking_power"]
    power=report((-2.,2.),3.)
    interval=power["power_only_speed_interval"]
    assert interval["lower_witness"]["pose"]=="positive" and interval["upper_witness"]["pose"]=="negative"
    assert (interval["minimum_rad_s"],interval["maximum_rad_s"])==pytest.approx((-.6,3/7))
    for bound,direction in ((interval["minimum_rad_s"],-math.inf),(interval["maximum_rad_s"],math.inf)):
        assert report((bound,bound),3.)["passes"]
        outside=math.nextafter(bound,direction)
        assert not report((outside,outside),3.)["power_only_speed_interval"]["feasible"]
    empty=report((1.,2.),3.)["power_only_speed_interval"]
    assert not empty["feasible"] and empty["maximum_rad_s"] is None
    zero=report((-1.,1.),0.)["power_only_speed_interval"]
    assert zero["minimum_rad_s"]==zero["maximum_rad_s"]==0.
    no_brake=report((0.,2.),0.,rows[:1])
    assert not no_brake["braking_observed"]
    assert no_brake["power_only_speed_interval"]["maximum_rad_s"]==2.


def test_rest_to_rest_signed_asymmetric_ramps_and_transition():
    from projects.manipulator.startup_torque import _rest_to_rest
    limits=dict(feasible=True,minimum_rad_s=-2.,maximum_rad_s=2.)
    for direction in (-1,1):
        for travel,profile in ((.5,"triangular"),(1.5,"triangular"),(2.,"trapezoidal")):
            r=_rest_to_rest(direction*travel,limits,(-4.,2.))
            assert r["feasible"] and r["profile"] == profile
            speed=r["peak_speed_rad_s"]
            t1,t2=r["acceleration_time_s"],r["deceleration_time_s"]
            assert speed == pytest.approx((2. if direction>0 else -4.)*t1)
            assert speed == pytest.approx((4. if direction>0 else -2.)*t2)
            assert r["travel_rad"] == pytest.approx(speed*((t1+t2)/2+r["cruise_time_s"]))
            assert r["minimum_time_s"] == pytest.approx(t1+t2+r["cruise_time_s"])
    assert _rest_to_rest(0.,limits,(0.,0.))["minimum_time_s"] == 0.
    assert _rest_to_rest(-1.,limits,(0.,1.))["reason"] == "acceleration_or_deceleration_unavailable"
    assert _rest_to_rest(-1.,dict(limits,minimum_rad_s=0.),(-1.,1.))["reason"] == "travel_direction_excluded"
    assert _rest_to_rest(1.,dict(limits,minimum_rad_s=.1),(-1.,1.))["reason"] == "rest_speed_excluded"


def test_power_limited_travel_estimates_are_diagnostic_per_ratio():
    kwargs=dict(payload_kg=20.6,payload_com_m=(.08,.04,.02),tool_mass_kg=.5,tool_com_m=(.051,0,0),
        section_overrides={"forearm":Section(.076,.043,.0036)},acceleration_range_rad_s2=(-4,4),speed_range_rad_s=(-2,1),
        rating_reserve=1/11,limits_nm=[10,190,135,15,69,15],
        additional_poses={"extended":[0]*6,"folded":[0,.7,-1.4,0,.7,0]},interior_samples=3,
        motor_ratios=[49,50,51],rotor_inertia_kg_m2=.0005,transmission=(.9,.8,.85),travel_rad=-1.5)
    with pytest.raises(ValueError,match="braking power cap"):
        startup_torque([0,.5,-1,.2,.5,.3],"j3_elbow",4.,**kwargs)
    run=startup_torque([0,.5,-1,.2,.5,.3],"j3_elbow",4.,braking_power_limit_w=205.5,**kwargs)
    motor=run["candidate"]["common_motion_motor_sizing"]
    travel=run["joint_travel_check"]
    assert travel["passes"] and len(travel["poses"])==9
    assert travel["poses"]["segment-1@2/4"]["end_rad"]==-2.
    assert motor["ratios_within_braking_power_and_joint_limits"] == [49.]
    for row,time in zip(motor["candidates"],(1.25,1.250247904,1.250743254),strict=True):
        estimate=row["shaft_braking_power"]["power_only_rest_to_rest"]
        assert estimate["minimum_time_s"] == pytest.approx(time)
        assert estimate["profile"] == "trapezoidal"


def test_joint_travel_uses_model_bounds_from_every_start_with_signed_boundary_replay():
    import math
    from projects.manipulator.startup_torque import _joint_travel_check
    joint=build_arm().actuated_joints()[2]
    poses={"folded":[0,0,-1.4,0,0,0],"extended":[0]*6,"same_elbow":[1,0,0,0,0,0]}
    case=_joint_travel_check(joint,2,poses,-1.5)
    assert case["passes"] and case["poses"]["folded"]["end_rad"] == pytest.approx(-2.9)
    assert case["lower_limiting_poses"]==["folded"] and case["upper_limiting_poses"]==["extended","same_elbow"]
    for endpoint,sign,expected in (("common_minimum_travel_rad",-math.inf,["folded"]),
                                   ("common_maximum_travel_rad",math.inf,["extended","same_elbow"])):
        bound=case[endpoint]
        assert _joint_travel_check(joint,2,poses,bound)["passes"]
        outside=_joint_travel_check(joint,2,poses,math.nextafter(bound,sign))
        assert not outside["passes"] and outside["failed_poses"]==expected


def test_tool_height_interior_minimum_and_invalid_strokes():
    import numpy as np
    from core.assembly import forward_kinematics
    from projects.manipulator.startup_torque import _joint_travel_check, _stroke_tip_height
    arm=build_arm()
    poses={"folded":[0,.7,-1.4,0,.7,0],"extended":[0]*6,"invalid":[0,0,-3,0,0,0]}
    travel=_joint_travel_check(arm.actuated_joints()[2],2,poses,-1.5)
    checks=_stroke_tip_height(arm,2,poses,travel,-.1)
    assert not checks["all_strokes_evaluated"] and not checks["all_strokes_pass"]
    assert checks["world_up"] == [0.,1.,0.]
    assert checks["poses"]["invalid"] == dict(status="joint_travel_exceeded")
    folded=checks["poses"]["folded"]
    assert min(folded["start_height_m"],folded["end_height_m"]) > -.1 > folded["minimum_height_m"]
    assert folded["joint_angle_at_minimum_rad"] == pytest.approx(-2.54473618142)
    assert folded["minimum_height_m"] == pytest.approx(-.10903824248)
    for key in ("extended","folded"):
        q=poses[key].copy()
        sampled=[]
        for delta in np.linspace(0,-1.5,401):
            q[2]=poses[key][2]+delta
            sampled.append(forward_kinematics(arm,q).tool_position()[1])
        assert checks["poses"][key]["minimum_height_m"] == pytest.approx(min(sampled),abs=1e-6)
    assert checks["lowest_valid_stroke"]["pose"] == "extended"
    none={"invalid":poses["invalid"]}
    bad=_stroke_tip_height(arm,2,none,_joint_travel_check(arm.actuated_joints()[2],2,none,-1.5),-2.)
    assert bad["lowest_valid_stroke"] is None and not bad["all_strokes_pass"]


def test_tool_height_invariant_under_world_vertical_yaw_and_forward_reverse_replay():
    from projects.manipulator.startup_torque import _joint_travel_check, _stroke_tip_height
    arm=build_arm()
    def stroke(axis,q,delta):
        poses={"p":q}
        check=_joint_travel_check(arm.actuated_joints()[axis],axis,poses,delta)
        return _stroke_tip_height(arm,axis,poses,check,None)["lowest_valid_stroke"]
    q=[0,.7,-1.4,0,.7,0]
    yaw=stroke(0,q,2.)
    assert yaw["minimum_height_m"] == pytest.approx(yaw["start_height_m"],abs=1e-14)
    rev=stroke(2,q,-1.5)
    q[2]-=1.5
    fwd=stroke(2,q,1.5)
    assert rev["joint_angle_at_minimum_rad"] == pytest.approx(fwd["joint_angle_at_minimum_rad"])
    assert rev["minimum_height_m"] == pytest.approx(fwd["minimum_height_m"])


def test_stock_floor_sweeps_exported_box_dimensions_and_stationary_parent():
    from itertools import product
    from xml.etree import ElementTree as ET
    import numpy as np
    from core.assembly import forward_kinematics, transform_point
    from core.assembly.urdf import assembly_to_urdf
    from projects.manipulator.arm import starting_sections
    from projects.manipulator.startup_torque import _joint_travel_check, _stroke_envelope_height
    arm=build_arm(starting_sections() | {"forearm":Section(.076,.043,.0036)})
    poses={"extended":[0]*6}
    travel=_joint_travel_check(arm.actuated_joints()[2],2,poses,-1.5)
    check=_stroke_envelope_height(arm,2,poses,travel,["forearm"],0.)
    w=check["lowest_valid_stroke"]
    assert w["minimum_height_m"] == pytest.approx(-.0197690216443)
    assert w["joint_angle_at_minimum_rad"] == pytest.approx(-1.34505028868)
    box=ET.fromstring(assembly_to_urdf(arm,2670.,envelopes=True)).find("./link[@name='forearm']/collision")
    size=np.fromstring(box.find("geometry/box").get("size"),sep=" ")
    center=np.fromstring(box.find("origin").get("xyz"),sep=" ")
    vertices=[center+np.asarray(signs)*size/2 for signs in product((-1,1),repeat=3)]
    grid=[]
    for angle in np.linspace(0,-1.5,301):
        frame=forward_kinematics(arm,[0,0,angle,0,0,0]).link_transforms["forearm"]
        grid.append(min(transform_point(frame,v)[1] for v in vertices))
    assert min(grid) == pytest.approx(w["minimum_height_m"],abs=1e-6)
    upstream=_stroke_envelope_height(arm,2,poses,travel,["upper_arm"],None)["lowest_valid_stroke"]
    assert upstream["travel_at_minimum_rad"] == 0.


def test_short_stroke_tip_clears_while_distal_flange_fails():
    kwargs=dict(payload_kg=20.6,payload_com_m=(.08,.04,.02),tool_mass_kg=.5,tool_com_m=(.051,0,0),
        section_overrides={"forearm":Section(.076,.043,.0036)},acceleration_range_rad_s2=(-4,4),speed_range_rad_s=(-2,1),
        rating_reserve=1/11,limits_nm=[10,190,135,15,69,15],additional_poses={"extended":[0]*6,"folded":[0,.7,-1.4,0,.7,0]},
        interior_samples=3,motor_ratios=[49],rotor_inertia_kg_m2=.0005,transmission=(.9,.8,.85),
        braking_power_limit_w=205.5,travel_rad=-.35,tip_floor_height_m=0.)
    def study(links):
        return startup_torque([0,.5,-1,.2,.5,.3],"j3_elbow",4.,stroke_envelope_links=links,**kwargs)
    forearm=study(["forearm"])
    for key,height in (("baseline",.06038555629),("candidate",.05756743816)):
        assert forearm[key]["link_envelope_height_check"]["lowest_valid_stroke"]["minimum_height_m"] == pytest.approx(height)
    distal=study(["forearm","wrist_roll_body","wrist_pitch_body","tool_flange"])
    assert distal["tool_tip_height_check"]["all_strokes_pass"]
    report=distal["candidate"]["link_envelope_height_check"]
    w=report["lowest_valid_stroke"]
    assert not report["all_strokes_pass"] and (w["pose"],w["link"]) == ("primary","tool_flange")
    assert w["minimum_height_m"] == pytest.approx(-.0234023859226)


def test_tool_local_boxes_descend_below_clear_tool_origin_without_affecting_loads():
    from core.assembly import forward_kinematics, transform_point
    kwargs=dict(acceleration_range_rad_s2=(-4,4),speed_range_rad_s=(-2,1),limits_nm=[10,190,135,15,69,15],
                additional_poses={"extended":[0]*6,"folded":[0,.7,-1.4,0,.7,0]},interior_samples=3,
                motor_ratios=[49],rotor_inertia_kg_m2=.0005,braking_power_limit_w=205.5,travel_rad=-.27,tip_floor_height_m=0.)
    primary=[0,.5,-1,.2,.5,.3]
    boxes=[("tool",.051,0,0,.102,.04,.04),("workpiece",.08,.04,.02,.08,.08,.08)]
    result=startup_torque(primary,"j3_elbow",4.,attachment_boxes=boxes,**kwargs)
    plain=startup_torque(primary,"j3_elbow",4.,**kwargs)
    assert result["baseline"]["joints"] == plain["baseline"]["joints"]
    assert result["tool_tip_height_check"]["all_strokes_pass"]
    report=result["attachment_height_check"]
    assert len(report["poses"])==9 and not report["all_strokes_pass"]
    w=report["lowest_valid_stroke"]
    assert w["pose"]=="primary" and w["attachment"]=="workpiece"
    assert w["minimum_height_m"]==pytest.approx(-.03059588331165)
    assert w["by_attachment"]["tool"]["minimum_height_m"]==pytest.approx(-.02630843485993)
    primary[2]-=.27
    direct=transform_point(forward_kinematics(build_arm(),primary).tool,[.12,0,.06])
    assert w["corner_world_m"]==pytest.approx(direct)
    assert not w["by_attachment"]["tool"]["passes"]


def test_attachment_box_validation_and_invalid_stroke():
    from projects.manipulator.startup_torque import _attachment_geometry, _sweep_boxes, _joint_travel_check
    box=("tool",1.,2.,3.,4.,5.,6.)
    for bad in ([None],[box,box],[(" ",*box[1:])],[("tool",0,0,0,-1,1,1)],
                [("tool",0,float("inf"),0,1,1,1)],[("tool",1,2,3)]):
        with pytest.raises(ValueError):
            _attachment_geometry(bad)
    arm=build_arm()
    poses={"end":[0,0,-3.,0,0,0]}
    travel=_joint_travel_check(arm.actuated_joints()[2],2,poses,-.27)
    corners,_=_attachment_geometry([box])
    report=_sweep_boxes(arm,2,poses,travel,corners,set(corners),0.,attached=True)
    assert not report["all_strokes_pass"] and report["lowest_valid_stroke"] is None


def test_floor_prefix_joint_limit_and_recovered_endpoint():
    import math
    from projects.manipulator.startup_torque import _floor_limited_prefix
    arm=build_arm()
    q={"folded":[0,.7,-1.4,0,.7,0]}
    def size(travel,floor):
        return _floor_limited_prefix(arm,2,q,travel,[],{},floor,0.)
    # Full-stroke end height is -0.0851 m, but crosses -0.10 m first.
    floor=size(-1.5,-.1)
    assert floor["status"]=="limited" and -1.14474 < floor["maximum_signed_prefix_rad"] < 0
    assert floor["limiting_witness"]["criterion"]=="tool_tip"
    assert size(-.1,-.1)["status"]=="full_request"
    invalid=size(-.1,.2)
    assert invalid["status"]=="invalid_start" and invalid["maximum_signed_prefix_rad"] is None
    joint=size(-2.,-10.)
    assert joint["limiting_witness"]["criterion"]=="joint_travel"
    assert math.nextafter(joint["maximum_signed_prefix_rad"],-math.inf)==joint["first_rejected_prefix_rad"]


def test_floor_prefix_combines_all_named_geometry_and_clearance():
    import math
    kwargs=dict(payload_kg=20.6,payload_com_m=(.08,.04,.02),tool_mass_kg=.5,tool_com_m=(.051,0,0),
        section_overrides={"forearm":Section(.076,.043,.0036)},acceleration_range_rad_s2=(-4,4),speed_range_rad_s=(-2,1),
        rating_reserve=1/11,limits_nm=[10,190,135,15,69,15],additional_poses={"extended":[0]*6,"folded":[0,.7,-1.4,0,.7,0]},
        interior_samples=3,motor_ratios=[49],rotor_inertia_kg_m2=.0005,braking_power_limit_w=205.5,travel_rad=-.27,
        tip_floor_height_m=0.,stroke_envelope_links=["forearm","wrist_roll_body","wrist_pitch_body","tool_flange"],
        attachment_boxes=[("tool",.051,0,0,.102,.04,.04),("workpiece",.08,.04,.02,.08,.08,.08)])
    r=startup_torque([0,.5,-1,.2,.5,.3],"j3_elbow",4.,size_floor_travel=True,floor_clearance_m=.005,**kwargs)
    prefix=r["candidate"]["floor_limited_travel"]
    ok,fail=prefix["maximum_signed_prefix_rad"],prefix["first_rejected_prefix_rad"]
    assert ok==pytest.approx(-.18975257420326) and math.nextafter(ok,-math.inf)==fail
    assert prefix["minimum_witness"]["attachment"]=="workpiece"
    lift=prefix["full_stroke_vertical_mount_lift"]
    assert lift["minimum_lift_m"] == pytest.approx(.03559588331164855)
    assert (lift["witness"]["attachment"],lift["witness"]["pose"]) == ("workpiece","primary")
    for delta,passes in ((ok,True),(fail,False)):
        replay=startup_torque([0,.5,-1,.2,.5,.3],"j3_elbow",4.,**(kwargs|{"tip_floor_height_m":.005,"travel_rad":delta}))
        assert replay["attachment_height_check"]["all_strokes_pass"] is passes


def test_full_stroke_lift_replays_rigid_translation_and_cannot_fix_angular_limits():
    from fractions import Fraction
    import math
    from projects.manipulator.startup_torque import _floor_limited_prefix
    arm=build_arm()
    args=(2,{"folded":[0,.7,-1.4,0,.7,0]},-1.5,["forearm"],{},.2,.005)
    result=_floor_limited_prefix(arm,*args)
    assert result["status"]=="invalid_start"
    lift=result["full_stroke_vertical_mount_lift"]
    minimum=lift["minimum_lift_m"]
    exact=Fraction(.2)+Fraction(.005)-Fraction(lift["witness"]["minimum_height_m"])
    assert Fraction(minimum)>=exact>Fraction(math.nextafter(minimum,0.))
    # Translate the world-base transform, then recompute the entire stroke.
    raised=arm.model_copy(deep=True)
    root=next(j for j in raised.joints if j.parent is None)
    root.origin[1][3]+=minimum+1e-6
    check=_floor_limited_prefix(raised,*args)
    assert check["status"]=="full_request"
    assert check["full_stroke_vertical_mount_lift"]["minimum_lift_m"]==0.
    assert check["minimum_witness"]["minimum_height_m"] == pytest.approx(.205001)
    blocked=_floor_limited_prefix(arm,2,args[1],-2.,[],{},-10.,0.)["full_stroke_vertical_mount_lift"]
    assert not blocked["feasible"] and blocked["minimum_lift_m"] is None
    assert blocked["witness"]["criterion"]=="joint_travel"


def test_mount_endpoint_reach_against_independently_translated_base_and_invalid_stroke():
    import numpy as np
    from core.assembly import forward_kinematics
    from projects.manipulator.startup_torque import _mount_lift_reach,_joint_travel_check
    arm=build_arm()
    poses={"primary":[0,.5,-1,.2,.5,.3],"extended":[0]*6,"invalid":[0,0,-3.,0,0,0]}
    travel=_joint_travel_check(arm.actuated_joints()[2],2,poses,-.27)
    lifted=arm.model_copy(deep=True)
    next(j for j in lifted.joints if j.parent is None).origin[1][3]+=.036
    result=_mount_lift_reach(arm,2,poses,travel,.036)
    assert result["outside_reach_bound_poses"]==["extended"] and not result["unresolved_poses"]
    assert result["invalid_stroke_poses"]==["invalid"]
    assert result["reach_bound_radius_m"]==pytest.approx(.600)
    assert result["reach_bound_center_world_m"]==pytest.approx([0.,.186,0.])
    assert result["poses"]["extended"]["reach_bound_excess_m"]==pytest.approx(.002842681,abs=1e-9)
    assert not result["all_endpoints_recovered"] and result["largest_residual_m"]==pytest.approx(.0029999447)
    for name in ("primary","extended"):
        row=result["poses"][name]
        actual=forward_kinematics(lifted,row["solution_angles_rad"]).tool_position()
        assert actual==pytest.approx(row["achieved_world_m"])
        assert np.linalg.norm(actual-row["target_world_m"])==pytest.approx(row["residual_m"])
        assert row["within_joint_limits"]
    zero=_mount_lift_reach(arm,2,{"primary":poses["primary"]},travel,0.)
    assert zero["all_endpoints_recovered"] and zero["largest_residual_m"]==0


def test_mount_reach_inside_sphere_with_inconclusive_ik_is_unresolved(monkeypatch):
    import importlib
    import numpy as np
    from core.assembly.kinematics import IKResult
    solver=importlib.import_module("projects.manipulator.startup_torque")
    arm=build_arm()
    poses={"bent":[0,.5,-1,.2,.5,.3]}
    travel=solver._joint_travel_check(arm.actuated_joints()[2],2,poses,-.27)
    monkeypatch.setattr(solver,"inverse_kinematics",lambda arm,target,q0,**kwargs: IKResult(np.array(q0),False,1,.036,[]))
    result=solver._mount_lift_reach(arm,2,poses,travel,.036)
    assert result["unresolved_poses"]==["bent"] and not result["outside_reach_bound_poses"]
    assert result["poses"]["bent"]["target_distance_from_bound_center_m"]<result["reach_bound_radius_m"]


def test_forearm_length_study_retains_targets_and_replays_extended_geometry():
    import numpy as np
    from core.assembly import forward_kinematics
    from projects.manipulator.startup_torque import _mount_lift_reach,_joint_travel_check,_forearm_length_candidates
    arm=build_arm()
    length=arm.link("forearm").length_m
    poses={"extended":[0]*6,"bent":[0,.5,-1,.2,.5,.3]}
    travel=_joint_travel_check(arm.actuated_joints()[2],2,poses,-.27)
    baseline=_mount_lift_reach(arm,2,poses,travel,.036)
    study=_forearm_length_candidates(arm,2,poses,travel,.036,baseline,[.01,-.001,.003,.005])
    assert study["length_changes_recovering_all_m"]==[.003,.005,.01]
    assert arm.link("forearm").length_m == length and arm.joint("j4_wrist_roll").origin[0][3]==length
    for row in study["candidates"]:
        delta=row["length_change_m"]
        reach=row["endpoint_reach"]
        assert row["forearm_length_m"]==pytest.approx(length+delta)
        assert reach["reach_bound_radius_m"]==pytest.approx(.6+delta)
        for name,e in reach["poses"].items():
            assert e["target_world_m"]==baseline["poses"][name]["target_world_m"]
            q=e["solution_angles_rad"]
            # Adding delta in forearm-local X translates all downstream frames by
            # delta times the original world forearm axis at this configuration.
            original=forward_kinematics(arm,q)
            actual=original.tool_position()+delta*original.link_transforms["forearm"][:3,0]+np.array([0,.036,0])
            assert actual==pytest.approx(e["achieved_world_m"],abs=1e-13)
            assert arm.within_limits(q,tol=0.)
    with pytest.raises(ValueError,match="length study"):
        startup_torque([0]*6,"j3_elbow",1.,forearm_length_changes_m=[.003])


def test_floor_aware_length_candidates_verify_world_geometry_and_orientation():
    import itertools
    import numpy as np
    from core.assembly import forward_kinematics
    kwargs=dict(acceleration_range_rad_s2=(-4,4),speed_range_rad_s=(-2,1),limits_nm=[10,190,135,15,69,15],
                additional_poses={"extended":[0]*6},motor_ratios=[49],rotor_inertia_kg_m2=.0005,
                braking_power_limit_w=205.5,travel_rad=-.27,mount_lift_reach_m=.036,
                forearm_length_changes_m=[.003,.005],floor_aware_endpoint_ik=True,tip_floor_height_m=0.,
                floor_clearance_m=.005,section_overrides={"forearm":Section(.076,.043,.0036)},
                stroke_envelope_links=["forearm","wrist_roll_body","wrist_pitch_body","tool_flange"],
                attachment_boxes=[("tool",.051,0,0,.102,.04,.04),("workpiece",.08,.04,.02,.08,.08,.08)])
    run=startup_torque([0,.5,-1,.2,.5,.3],"j3_elbow",4.,**kwargs)
    short,long=run["mount_lift_forearm_length_study"]["candidates"]
    assert short["endpoint_reach"]["all_endpoints_recovered"]
    assert short["endpoint_reach"]["floor_aware_ik"]["unresolved_poses"]==["extended"]
    result=long["endpoint_reach"]["floor_aware_ik"]
    assert result["all_endpoints_recovered"]
    arm=build_arm()
    arm.joint("j4_wrist_roll").origin[0][3]+=.005
    arm.link("forearm").length_m+=.005
    arm.joint("j1_base_yaw").origin[1][3]+=.036
    for name,row in result["poses"].items():
        q=row["solution_angles_rad"]
        pose=forward_kinematics(arm,q)
        assert arm.within_limits(q,tol=0.)
        assert np.linalg.norm(pose.tool_position()-row["target_world_m"])<=1e-6
        low=pose.tool_position()[1]
        for link_name in kwargs["stroke_envelope_links"]:
            link=arm.link(link_name)
            section=kwargs["section_overrides"].get(link_name,link.genome.section)
            for point in itertools.product([0,link.length_m],[-section.outer_height_m/2,section.outer_height_m/2],
                                           [-section.outer_width_m/2,section.outer_width_m/2]):
                low=min(low,(pose.link_transforms[link_name]@[*point,1])[1])
        for _,x,y,z,sx,sy,sz in kwargs["attachment_boxes"]:
            for signs in itertools.product((-1,1),repeat=3):
                corner=np.array([x,y,z])+np.array(signs)*[sx/2,sy/2,sz/2]
                low=min(low,(pose.tool@[*corner,1])[1])
        assert low>=.005 and low==pytest.approx(row["minimum_height_m"],abs=1e-12)
    assert result["poses"]["extended"]["orientation_deviation_rad"]==pytest.approx(np.deg2rad(6.034623),rel=1e-5)
    with pytest.raises(ValueError,match="Floor-aware"):
        startup_torque([0]*6,"j3_elbow",1.,floor_aware_endpoint_ik=True)


def test_floor_aware_orientation_gate_accepts_equality_and_separates_position_recovery():
    import math
    kwargs=dict(acceleration_range_rad_s2=(-4,4),speed_range_rad_s=(-2,1),limits_nm=[10,190,135,15,69,15],
                additional_poses={"extended":[0]*6},motor_ratios=[49],rotor_inertia_kg_m2=.0005,
                braking_power_limit_w=205.5,travel_rad=-.27,mount_lift_reach_m=.036,forearm_length_changes_m=[.004],
                floor_aware_endpoint_ik=True,tip_floor_height_m=0.,floor_clearance_m=.005,
                section_overrides={"forearm":Section(.076,.043,.0036)},
                stroke_envelope_links=["forearm","wrist_roll_body","wrist_pitch_body","tool_flange"],
                attachment_boxes=[("tool",.051,0,0,.102,.04,.04),("workpiece",.08,.04,.02,.08,.08,.08)])
    def solve(tol):
        run=startup_torque([0,.5,-1,.2,.5,.3],"j3_elbow",4.,endpoint_orientation_tolerance_rad=tol,**kwargs)
        return run["mount_lift_forearm_length_study"]["candidates"][0]["endpoint_reach"]["floor_aware_ik"]
    strict=solve(math.radians(10))
    assert strict["all_endpoints_recovered"] and strict["orientation_gate"]["accepted_poses"]==["extended"]
    assert strict["orientation_gate"]["geometrically_excluded_by_attachment"]==["primary"]
    corner=strict["poses"]["primary"]["attachment_orientation_bound"]["limiting_corner"]
    assert corner["attachment"]=="tool" and corner["minimum_shortfall_m"]==pytest.approx(.0146421871)
    boundary=strict["poses"]["primary"]["orientation_deviation_rad"]
    assert solve(boundary)["orientation_gate"]["all_endpoints_accepted"]
    assert not solve(math.nextafter(boundary,0.))["orientation_gate"]["all_endpoints_accepted"]
    for bad in (-1e-6,math.inf,math.nan,math.pi+.1):
        with pytest.raises(ValueError,match="orientation tolerance"):
            solve(bad)


def test_attachment_spherical_cap_uses_position_tolerance_and_guard():
    import math
    import numpy as np
    from projects.manipulator.endpoint_floor_ik import _attachment_orientation_bound
    target=np.array([0.,0.,0.])
    up=np.array([0.,1.,0.])
    def evaluate(vertex,height,cap):
        return _attachment_orientation_bound(target,np.eye(3),{"tool":[np.array(vertex)]},height,cap,.01,up)
    # A horizontal unit lever raised by 30 degrees gains exactly 0.5 m vertically.
    exact=evaluate((1,0,0),.51,math.pi/6)
    assert not exact["excludes_orientation_tolerance"]
    assert exact["limiting_corner"]["maximum_height_m"] == pytest.approx(.51)
    assert exact["necessary_angle_witness"]["minimum_required_angle_rad"] == pytest.approx(math.pi/6)
    assert not evaluate((1,0,0),math.nextafter(.51,math.inf),math.pi/6)["excludes_orientation_tolerance"]
    assert evaluate((1,0,0),.510001,math.pi/6)["excludes_orientation_tolerance"]
    # Full rotation cannot raise an on-origin corner, and an upward lever saturates at its radius.
    assert evaluate((0,0,0),.011,math.pi)["necessary_angle_witness"]["excluded_even_at_pi"]
    assert evaluate((0,1,0),1.011,math.pi)["excludes_orientation_tolerance"]
    assert not evaluate((0,-1,0),1.01,math.pi)["excludes_orientation_tolerance"]


def test_named_endpoint_layouts_hold_targets_and_loads_fixed():
    import json
    import math
    from pathlib import Path
    path=Path(__file__).resolve().parents[1]/"projects/manipulator/endpoint_attachment_layouts.json"
    layouts=json.loads(path.read_text())
    kwargs=dict(acceleration_range_rad_s2=(-4,4),speed_range_rad_s=(-2,1),limits_nm=[10,190,135,15,69,15],
                additional_poses={"extended":[0]*6,"folded":[0,.7,-1.4,0,.7,0]},interior_samples=3,
                motor_ratios=[49],rotor_inertia_kg_m2=.0005,braking_power_limit_w=205.5,travel_rad=-.27,
                mount_lift_reach_m=.036,forearm_length_changes_m=[.004],floor_aware_endpoint_ik=True,
                tip_floor_height_m=0.,floor_clearance_m=.005,section_overrides={"forearm":Section(.076,.043,.0036)},
                stroke_envelope_links=["forearm","wrist_roll_body","wrist_pitch_body","tool_flange"],
                endpoint_orientation_tolerance_rad=math.radians(10),payload_kg=20.6,payload_com_m=(.08,.04,.02),
                tool_mass_kg=.5,tool_com_m=(.051,0,0))
    result=startup_torque([0,.5,-1,.2,.5,.3],"j3_elbow",4.,attachment_layouts=layouts,**kwargs)
    original=result["mount_lift_endpoint_reach"]
    study=result["mount_lift_forearm_length_study"]["candidates"][0]["endpoint_reach"]["attachment_layout_study"]
    for name,counts in zip(layouts,[(2,7,0),(7,2,0),(8,0,1),(8,0,1)],strict=True):
        row=study[name]
        assert tuple(len(row[key]) for key in ("accepted_poses","excluded_poses","unknown_poses"))==counts
        assert row["status"]==("excluded" if counts[1] else "unknown")
        for pose,sol in row["endpoint_ik"]["poses"].items():
            assert sol["target_world_m"]==original["poses"][pose]["target_world_m"]
    assert result["tool_mass_kg"]==.5 and result["tool_com_m"]==[.051,0.,0.]
    assert result["payload_kg"]==20.6 and result["payload_com_m"]==[.08,.04,.02]
    with pytest.raises(ValueError,match="layout"):
        startup_torque([0,.5,-1,.2,.5,.3],"j3_elbow",4.,attachment_layouts={"missing":[]},**kwargs)

    offset=json.loads(path.with_name("offset_grip.json").read_text())
    kwargs["section_overrides"]["tool_flange"]=Section(.032,.032,.004)
    revised=startup_torque([0,.5,-1,.2,.5,.3],"j3_elbow",4.,attachment_layouts=offset,**kwargs)
    reach=revised["mount_lift_forearm_length_study"]["candidates"][0]["endpoint_reach"]
    row=reach["attachment_layout_study"]["offset_grip"]
    assert row["status"]=="feasible" and len(row["accepted_poses"])==9
    assert min(p["minimum_height_m"] for p in row["endpoint_ik"]["poses"].values()) == pytest.approx(.0067337224)


def test_explicit_offset_layout_static_ratings_match_independent_weight_moments():
    import json
    import math
    import numpy as np
    from pathlib import Path
    from core.assembly import forward_kinematics, gravity_vector, transform_point
    from projects.manipulator.arm import starting_sections
    root=Path(__file__).resolve().parents[1]/"projects/manipulator"
    layouts=json.loads((root/"offset_grip.json").read_text())
    loads=json.loads((root/"offset_grip_loads.json").read_text())
    sections={"forearm":Section(.076,.043,.0036),"tool_flange":Section(.032,.032,.004)}
    kwargs=dict(acceleration_range_rad_s2=(-4,4),speed_range_rad_s=(-2,1),
                additional_poses={"extended":[0]*6,"folded":[0,.7,-1.4,0,.7,0]},interior_samples=3,
                motor_ratios=[49],rotor_inertia_kg_m2=.0005,braking_power_limit_w=205.5,travel_rad=-.27,
                mount_lift_reach_m=.036,forearm_length_changes_m=[.004],floor_aware_endpoint_ik=True,
                tip_floor_height_m=0.,floor_clearance_m=.005,section_overrides=sections,rating_reserve=1/11,
                stroke_envelope_links=["forearm","wrist_roll_body","wrist_pitch_body","tool_flange"],
                endpoint_orientation_tolerance_rad=math.radians(10),attachment_layouts=layouts)
    def solve(shoulder,tcp_limit=.00037,wall_cases=None):
        r=startup_torque([0,.5,-1,.2,.5,.3],"j3_elbow",4.,limits_nm=[10,shoulder,135,15,69,15],
                         attachment_layout_loads=loads,forearm_stress_limit_pa=7e6,tool_bending_limit_m=.00037,
                         tcp_bending_limit=[.1,0.,0.,tcp_limit],layout_forearm_wall_cases_m=wall_cases,**kwargs)
        return r["mount_lift_forearm_length_study"]["candidates"][0]["endpoint_reach"]["attachment_layout_study"]["offset_grip"]
    result=solve(190,wall_cases=[(.003,-.0002,.0002),(.0032,-.0002,.0002)])
    wall_study=result["static_wall_study"]
    assert wall_study["passing_nominal_walls_m"]==wall_study["fully_verified_nominal_walls_m"]==[.0032]
    light,heavy=wall_study["options"]
    assert light["nominal_eligible"] and not light["eligible"] and heavy["eligible"]
    thin=light["endpoints"]["minimum"]
    assert thin["holding_passes"] and not thin["structure_passes"]
    stress_thin=thin["structural_peaks"]["forearm_root_normal_stress"]
    assert stress_thin["pose"]=="extended" and stress_thin["headroom_pa"]==pytest.approx(-3801.3629)
    assert thin["structural_peaks"]["tcp_bending"]["passes"]
    assert heavy["endpoints"]["minimum"]["structural_peaks"]==light["structural_peaks"]
    assert heavy["endpoints"]["maximum"]["holding_by_joint"]["j2_shoulder"]["minimum_rating_nm"]==pytest.approx(142.636221324)
    # Hollow stock mass independently calculated from the actual extended length.
    for item in (light,thin,heavy,heavy["endpoints"]["maximum"]):
        w=item["wall_m"]
        assert item["forearm_mass_kg"]==pytest.approx(2670*(build_arm().link("forearm").length_m+.004)*
                                                      (.076*.043-(.076-2*w)*(.043-2*w)))
    holding=result["static_holding"]
    assert result["geometry_and_holding_verified"] and len(holding["poses"])==9
    assert holding["governing_by_joint"]["j2_shoulder"]["minimum_rating_nm"]==pytest.approx(142.69196096)
    arm=build_arm(starting_sections()|sections)
    arm.link("forearm").length_m+=.004
    arm.joint("j4_wrist_roll").origin[0][3]+=.004
    pose=forward_kinematics(arm,result["endpoint_ik"]["poses"]["extended"]["solution_angles_rad"])
    joints=arm.ordered_joints()
    for i,j in enumerate(joints):
        points=[(arm.link(k.child).mass_kg(2670.),transform_point(pose.link_transforms[k.child],arm.link(k.child).com_local()))
                for k in joints[i:]]
        points.extend([(0.5,transform_point(pose.tool,[.025,.011,0])),(20.6,transform_point(pose.tool,[.01,.061,0]))])
        moment=sum(np.cross(p-pose.joint_origins[j.name],m*gravity_vector()) for m,p in points)
        expected=-moment@pose.joint_axes[j.name]
        assert holding["poses"]["extended"]["joints"][j.name]["signed_holding_nm"]==pytest.approx(expected)
    structure=result["static_structure"]
    assert result["geometry_holding_and_structure_verified"] and len(structure["poses"])==9
    stress=structure["worst"]["forearm_root_normal_stress"]
    assert (stress["pose"],stress["corner"])==("extended","+y,-z")
    assert stress["signed_pa"]==pytest.approx(5656571.31314)
    # Independent root-section equilibrium using all distal point weights, including forearm self weight.
    frame=pose.link_transforms["forearm"]
    weights=[(arm.link(k.child).mass_kg(2670.),transform_point(pose.link_transforms[k.child],arm.link(k.child).com_local()))
             for k in joints[2:]]
    weights += [(0.5,transform_point(pose.tool,[.025,.011,0])),(20.6,transform_point(pose.tool,[.01,.061,0]))]
    moment=frame[:3,:3].T@sum(np.cross(p-frame[:3,3],m*gravity_vector()) for m,p in weights)
    force=frame[:3,:3].T@(sum(m for m,_ in weights)*gravity_vector())
    props=arm.link("forearm").genome.section_properties()
    expected=abs(force[0])/props.area_m2+abs(moment[2])/props.s_x_m3+abs(moment[1])/props.s_y_m3
    assert stress["peak_pa"]==pytest.approx(expected,rel=1e-10)
    assert structure["worst"]["tool_origin_bending"]["peak_m"]==pytest.approx(.000258638188)
    assert structure["worst"]["tcp_bending"]["peak_m"]==pytest.approx(.000319093098)
    restricted=solve(190,.0003)
    assert restricted["geometry_and_holding_verified"] and not restricted["geometry_holding_and_structure_verified"]
    assert not restricted["static_structure"]["poses"]["extended"]["passes"]
    failed=solve(140.)
    assert failed["status"]=="feasible" and not failed["geometry_and_holding_verified"]
    with pytest.raises(ValueError,match="layout load requires"):
        startup_torque([0,.5,-1,.2,.5,.3],"j3_elbow",4.,limits_nm=[10]*6,
                       attachment_layout_loads={"offset_grip":{"payload_kg":20.6}},**kwargs)


def test_wall_eligibility_reports_omitted_limits_or_unverified_geometry():
    from core.materials import get_material
    from projects.manipulator.startup_torque import _layout_wall_study
    arm=build_arm()
    ik={"poses":{"extended":{"status":"recovered","solution_angles_rad":[0]*6}}}
    load=dict(payload_kg=0.,tool_mass_kg=0.,payload_com_m=[0]*3,tool_com_m=[0]*3)
    for stress,bending,geometry in ((None,.1,"feasible"),(1e9,None,"feasible"),(1e9,.1,"unknown")):
        study=_layout_wall_study(arm,ik,load,get_material(arm.material_id),[1000]*6,0.,stress,bending,None,
                                 {.003:(-.0002,.0002)},geometry)
        assert study["passing_nominal_walls_m"]==[.003]
        assert study["fully_verified_nominal_walls_m"]==[]


def test_layout_startup_torque_recovered_wall_variants_against_point_velocity_differences():
    import json, math
    import numpy as np
    from pathlib import Path
    from core.assembly import forward_kinematics,transform_point
    from physics.dynamics.equations import mass_matrix
    from projects.manipulator.arm import starting_sections
    root=Path(__file__).resolve().parents[1]/"projects/manipulator"
    loads=json.loads((root/"offset_grip_loads.json").read_text())
    sections={"forearm":Section(.076,.043,.0036),"tool_flange":Section(.032,.032,.004)}
    kwargs=dict(acceleration_range_rad_s2=(-4,4),speed_range_rad_s=(-2,1),rating_reserve=1/11,
                additional_poses={"extended":[0]*6,"folded":[0,.7,-1.4,0,.7,0]},interior_samples=3,
                motor_ratios=[49],rotor_inertia_kg_m2=.0005,braking_power_limit_w=205.5,travel_rad=-.27,
                mount_lift_reach_m=.036,forearm_length_changes_m=[.004],floor_aware_endpoint_ik=True,
                tip_floor_height_m=0.,floor_clearance_m=.005,section_overrides=sections,
                stroke_envelope_links=["forearm","wrist_roll_body","wrist_pitch_body","tool_flange"],
                endpoint_orientation_tolerance_rad=math.radians(10),layout_startup_torque=True,
                attachment_layouts=json.loads((root/"offset_grip.json").read_text()),attachment_layout_loads=loads,
                layout_forearm_wall_cases_m=[(.0031,-.0002,.0002)],forearm_stress_limit_pa=7e6,tcp_bending_limit=[.1,0,0,.00037])
    def check(shoulder,additional=None,size_joint=None,elbow=135,**overrides):
        result=startup_torque([0,.5,-1,.2,.5,.3],"j3_elbow",4.,limits_nm=[10,shoulder,elbow,15,69,15],layout_joint_accelerations=additional,size_layout_acceleration=size_joint,size_layout_acceleration_scale=size_joint is not None,layout_startup_forearm_stress_limit_pa=7e6 if size_joint else None,layout_startup_tcp_bending_limit=[.1,0,0,.00037] if size_joint else None,**(kwargs|overrides))
        return result["mount_lift_forearm_length_study"]["candidates"][0]["endpoint_reach"]["attachment_layout_study"]["offset_grip"]
    row=check(190)
    study=row["static_wall_study"]
    incomplete=study["startup_stock_selection"]
    assert incomplete["status"]=="incomplete_requirements" and incomplete["selected_nominal_wall_m"] is None
    assert set(incomplete["missing_requirements"])=={"startup_forearm_stress","startup_tcp_bending"}
    assert study["static_and_startup_verified_nominal_walls_m"]==[.0031]
    thick=study["options"][0]["endpoints"]["maximum"]
    joint=thick["startup_torque"]["governing_by_joint"]["j2_shoulder"]
    assert joint["pose"]=="extended" and joint["minimum_rating_nm"]==pytest.approx(167.244737955)
    arm=build_arm(starting_sections()|sections|{"forearm":Section(.076,.043,thick["wall_m"])})
    arm.link("forearm").length_m+=.004
    arm.joint("j4_wrist_roll").origin[0][3]+=.004
    q=np.array(row["endpoint_ik"]["poses"]["extended"]["solution_angles_rad"])
    column=mass_matrix(arm,q,2670.)[:,2].copy()
    h=1e-6
    for mass,com in ((.5,[.025,.011,0]),(20.6,[.01,.061,0])):
        directions=[]
        for dq in np.eye(6)*h:
            plus=transform_point(forward_kinematics(arm,q+dq).tool,com)
            minus=transform_point(forward_kinematics(arm,q-dq).tool,com)
            directions.append((plus-minus)/(2*h))
        column+=mass*np.asarray(directions)@directions[2]
    for i,j in enumerate(arm.actuated_joints()):
        actual=thick["startup_torque"]["poses"]["extended"]["joints"][j.name]
        assert actual["inertia_column_kg_m2"]==pytest.approx(column[i],abs=2e-9)
        assert actual["signed_endpoint_torques_nm"]==pytest.approx(actual["gravity_nm"]+column[i]*np.array([-4.,4.]))
    weak=check(160)["static_wall_study"]
    assert weak["fully_verified_nominal_walls_m"]==[.0031]
    assert weak["static_and_startup_verified_nominal_walls_m"]==[]

    coupled=check(190,[("j2_shoulder",-3.,3.)],"j2_shoulder")["static_wall_study"]
    option=coupled["options"][0]
    bound=option["common_startup_joint_interval"]
    assert bound["minimum_rad_s2"]==-3. and bound["maximum_rad_s2"]==pytest.approx(2.530109418912165)
    assert bound["upper_witness"]==dict(stock="maximum",wall_m=.0033,constraint="output_rating",
        pose="extended",output_joint="j2_shoulder",other_accelerations_rad_s2={"j3_elbow":4.})
    from fractions import Fraction
    def within_ratings(accel):
        for wall in (option,*option["endpoints"].values()):
            for sample in wall["startup_torque"]["poses"].values():
                for r in sample["joints"].values():
                    coeff=r["inertia_coefficients_kg_m2"]
                    for elbow in [-4,4]:
                        torque=Fraction(r["gravity_nm"])+Fraction(coeff["j2_shoulder"])*Fraction(accel)+Fraction(coeff["j3_elbow"])*elbow
                        if abs(torque)>Fraction(r["current_rating_nm"])*(1-Fraction(1/11)):
                            return False
        return True
    no_match=coupled["startup_stock_selection"]
    assert no_match["status"]=="no_match"
    assert {x["check"] for x in no_match["candidates"][0]["rejection_reasons"]}=={
        "startup_joint_output","startup_forearm_root_stress","startup_tcp_bending"}
    catalog=check(210,[("j2_shoulder",-3.,3.)],"j2_shoulder",elbow=145,
                  layout_forearm_wall_cases_m=[(.0074,-.0002,.0002),(.007,-.0002,.0002),(.0072,-.0002,.0002)])
    selection=catalog["static_wall_study"]["startup_stock_selection"]
    assert selection["status"]=="selected" and selection["selected_nominal_wall_m"]==.0072
    assert [r["passes"] for r in selection["candidates"]]==[False,True,True]
    reason,=selection["candidates"][0]["rejection_reasons"]
    assert (reason["check"],reason["stock"],reason["pose"])==("startup_tcp_bending","minimum","extended")
    assert reason["headroom_m"]==pytest.approx(-1.1282970351358e-6)
    bending=option["startup_tcp_bending_across_walls"]
    assert bending["worst"]["stock"]=="minimum" and not bending["all_starts_verified"]
    stress=option["startup_forearm_root_stress_across_walls"]
    assert stress["worst"]["stock"]=="minimum"
    assert not stress["all_starts_verified"] and stress["headroom_pa"]<0
    scale=option["common_startup_acceleration_scale_interval"]
    assert scale["minimum_scale"]==0. and scale["status"]=="limited"
    assert scale["upper_witness"]==dict(stock="maximum",wall_m=.0033,constraint="output_rating",
        pose="extended",output_joint="j2_shoulder",unscaled_accelerations_rad_s2={"j3_elbow":4.,"j2_shoulder":3.})
    def scale_passes(factor):
        for wall in (option,*option["endpoints"].values()):
            for sample in wall["startup_torque"]["poses"].values():
                for r in sample["joints"].values():
                    coefficients=r["inertia_coefficients_kg_m2"]
                    excursion=(4*abs(Fraction(coefficients["j3_elbow"]))+3*abs(Fraction(coefficients["j2_shoulder"])))
                    if abs(Fraction(r["gravity_nm"]))+Fraction(factor)*excursion>Fraction(r["current_rating_nm"])*(1-Fraction(1/11)):
                        return False
        return True
    assert scale_passes(scale["maximum_scale"])
    assert not scale_passes(math.nextafter(scale["maximum_scale"],math.inf))
    assert within_ratings(-3.) and within_ratings(bound["maximum_rad_s2"])
    assert not within_ratings(math.nextafter(bound["maximum_rad_s2"],math.inf))
    assert coupled["fully_verified_nominal_walls_m"]==[.0031] and coupled["static_and_startup_verified_nominal_walls_m"]==[]
    witness=coupled["options"][0]["startup_governing_by_joint_across_walls"]["j2_shoulder"]
    assert (witness["stock"],witness["pose"])==("maximum","extended")
    assert witness["minimum_rating_nm"]==pytest.approx(194.2260952)
    assert witness["governing_combinations"][0]["accelerations_rad_s2"]=={"j3_elbow":4.,"j2_shoulder":3.}
    upgraded=check(195,[("j2_shoulder",-3.,3.)])["static_wall_study"]
    assert upgraded["static_and_startup_verified_nominal_walls_m"]==[.0031]


def test_coupled_output_corners_report_mixed_signs_and_ties():
    from projects.manipulator.startup_torque import _coupled_output_ratings
    import numpy as np
    r=_coupled_output_ratings(["a","b"],[0.,2.],np.array([[2.,-1.],[0.,1.]]),
                              {"a":[-3.,3.],"b":[-4.,4.]},0.,[10.,5.])
    a,b=r["joints"].values()
    assert {tuple(c["accelerations_rad_s2"].values()) for c in a["governing_combinations"]}=={(-3.,4.),(3.,-4.)}
    assert a["minimum_output_nm"]==-10 and a["maximum_output_nm"]==10 and a["passes"]
    assert b["minimum_rating_nm"]==6 and not b["passes"]
    assert len(b["governing_combinations"])==2

def test_layout_acceleration_sizing_constant_overloads_and_skipped_poses():
    from projects.manipulator.startup_torque import _size_layout_interval
    row=dict(gravity_nm=-3.,inertia_coefficients_kg_m2={"a":1.,"b":1.},current_rating_nm=1.)
    case=dict(joint_acceleration_ranges_rad_s2={"a":[-4.,4.],"b":[0.,1.]},reserve_fraction=0.,
              poses={"test":{"joints":{"out":row}}},skipped_poses=[])
    def size():
        return _size_layout_interval([({},case)],"a")
    assert (size()["minimum_rad_s2"],size()["maximum_rad_s2"])==(2.,3.)
    row["inertia_coefficients_kg_m2"]["a"]=0.
    assert size()["status"]=="infeasible" and size()["constant_overload"]["output_joint"]=="out"
    case["skipped_poses"]=["unresolved"]
    assert size()["status"]=="unassessed_poses" and size()["feasible"] is None

def test_uniform_startup_scale_positive_minimum_infeasibility_and_missing_pose():
    from projects.manipulator.startup_torque import _size_layout_interval
    row=dict(gravity_nm=3.,inertia_column_kg_m2=-2.,current_rating_nm=2.)
    case=dict(moving_joint="a",joint_acceleration_ranges_rad_s2={"a":[1.,2.]},reserve_fraction=0.,
              poses={"p":{"joints":{"out":row}}},skipped_poses=[])
    def size():
        return _size_layout_interval([({},case)])
    assert (size()["minimum_scale"],size()["maximum_scale"])==(.5,1.)
    assert size()["lower_witness"]["unscaled_accelerations_rad_s2"]=={"a":1.}
    row["inertia_column_kg_m2"]=0.
    assert size()["status"]=="infeasible" and size()["constant_overload"]["output_joint"]=="out"
    row["gravity_nm"]=0.
    assert size()["status"]=="full_request"
    case["skipped_poses"]=["missing"]
    assert size()["status"]=="unassessed_poses" and size()["maximum_scale"] is None

def test_forearm_startup_stress_gravity_and_coupled_root_moment():
    import numpy as np
    from core.assembly import forward_kinematics,geometric_jacobian,joint_torques,gravity_vector,transform_point
    from core.materials import get_material
    from physics.dynamics.equations import mass_matrix
    from projects.manipulator.payload_bending import beam_response
    from projects.manipulator.startup_stress import forearm_startup_stress

    arm=build_arm()
    q=[0,.5,-1.,.2,.5,.3]
    material=get_material(arm.material_id)
    density=material.density_kg_m3
    load=dict(tool_mass_kg=.5,tool_com_m=[.025,.011,0],payload_kg=20.6,payload_com_m=[.01,.061,0])
    still=forearm_startup_stress(arm,q,density,load,{"j3_elbow":[0.,0.]})
    beam=beam_response(arm,{"q":q},material,load["payload_kg"],load["tool_mass_kg"],
                       load["tool_com_m"],payload_com_m=load["payload_com_m"])
    assert still["peak_pa"]==pytest.approx(beam["beam_peaks"]["forearm"]["root_normal_stress_pa"])
    result=forearm_startup_stress(arm,q,density,load,{"j2_shoulder":[-3.,3.],"j3_elbow":[-4.,4.]})
    pose=forward_kinematics(arm,q)
    accelerations=np.zeros(6)
    accelerations[1:3]=list(result["accelerations_rad_s2"].values())
    outputs=joint_torques(arm,q,density)+mass_matrix(arm,q,density)@accelerations
    for mass,center in ((.5,load["tool_com_m"]),(20.6,load["payload_com_m"])):
        jac=geometric_jacobian(arm,q,transform_point(pose.tool,center))[:3]
        outputs+=mass*jac.T@(jac@accelerations-gravity_vector())
    moment=pose.link_transforms["forearm"][:3,:3]@result["root_moment_local_nm"]
    assert -(moment@pose.joint_axes["j3_elbow"])==pytest.approx(outputs[2],abs=1e-11)


def test_startup_working_point_bending_gravity_and_eccentric_point_inertia():
    import numpy as np
    from core.assembly import forward_kinematics,gravity_vector,position_jacobian,transform_point
    from core.materials import get_material
    from projects.manipulator.payload_bending import beam_response
    from projects.manipulator.startup_stress import startup_tcp_bending
    arm=build_arm()
    material=get_material(arm.material_id)
    load=dict(tool_mass_kg=.5,tool_com_m=[.025,.011,0],payload_kg=20.6,payload_com_m=[.08,0,0])
    tcp=[.10,.01,-.02]
    def displacement(q,a,data):
        return np.array(startup_tcp_bending(arm,q,material,data,{"j3_elbow":[a,a]},tcp)["world_vector_m"])
    def static(q,data):
        beam=beam_response(arm,{"q":q},material,data["payload_kg"],data["tool_mass_kg"],data["tool_com_m"],
                           payload_com_m=data["payload_com_m"])
        row=beam["tool_bending"]["poses"]["q"]
        return forward_kinematics(arm,q).tool[:3,:3]@(row["displacement_tool_m"]+np.cross(row["rotation_tool_rad"],tcp))
    bent=[0,.5,-1,.2,.5,.3]
    assert displacement(bent,0.,load)==pytest.approx(static(bent,load),abs=1e-15)
    # At extension the point acceleration is vertical. Its beam response equals
    # that of an independently gravity-loaded point scaled by (g - a)/g.
    q=[0.]*6
    unloaded=load|{"payload_kg":0.}
    point=transform_point(forward_kinematics(arm,q).tool,load["payload_com_m"])
    acceleration=4.*position_jacobian(arm,q,point)[:,2]
    g=gravity_vector()
    factor=1-acceleration@g/(g@g)
    assert g-acceleration==pytest.approx(factor*g)
    expected=factor*(static(q,load)-static(q,unloaded))
    assert displacement(q,4.,load)-displacement(q,4.,unloaded)==pytest.approx(expected,abs=1e-15)


def test_startup_outer_profile_comparison_reruns_actual_forearm_floor_geometry(monkeypatch):
    from projects.manipulator.startup_torque import compare_startup_profiles
    kwargs=dict(attachment_layouts={"probe":[["point",0,0,0,.001,.001,.001]]},
                attachment_layout_loads={"probe":dict(tool_mass_kg=0.,tool_com_m=[0]*3,payload_kg=1.,payload_com_m=[0]*3)},
                limits_nm=[1000]*6,acceleration_range_rad_s2=(-1.,1.),speed_range_rad_s=(-1.,1.),
                additional_poses={"home":[0]*6},motor_ratios=[49],rotor_inertia_kg_m2=.0005,braking_power_limit_w=1000.,
                travel_rad=0.,mount_lift_reach_m=0.,floor_aware_endpoint_ik=True,tip_floor_height_m=-1.,
                forearm_stress_limit_pa=1e9,tcp_bending_limit=[.1,0,0,1.],layout_startup_torque=True,
                layout_startup_forearm_stress_limit_pa=1e9,layout_startup_tcp_bending_limit=[.1,0,0,1.])
    options=[(.076,.043,.004,-.0002,.0002),(.096,.043,.004,-.0002,.0002)]
    result=compare_startup_profiles([0.]*6,"j3_elbow",1.,layout_profiles_m=options,**kwargs)
    assert result["stroke_envelope_links"]==["forearm"]
    group,=result["comparisons"]
    light,tall=group["candidates"]
    assert group["status"]=="selected" and group["selected"]["outer_height_m"]==.076
    assert light["passes"] and tall["passes"]
    assert "stock_envelope_m" not in group
    constrained=compare_startup_profiles([0.]*6,"j3_elbow",1.,layout_profiles_m=options,
        layout_stock_pareto=True,layout_stock_envelope_m=(.076,.043),**kwargs)["comparisons"][0]
    fit,oversize=constrained["candidates"]
    assert fit["stock_envelope"]["outer_height_headroom_m"]==fit["stock_envelope"]["outer_width_headroom_m"]==0.
    assert fit["pareto"]["status"]=="nondominated" and oversize["pareto"]["status"]=="rejected"
    assert oversize["rejection_reasons"][-1]["check"]=="stock_outer_height" and not oversize["passes"]
    assert constrained["selected"]["outer_height_m"]==.076
    for envelope in ((.076,),(.076,0.),(float("nan"),.043),(.076,float("inf"))):
        with pytest.raises(ValueError,match="Stock envelope"):
            compare_startup_profiles([0.]*6,"j3_elbow",1.,layout_profiles_m=options,layout_stock_envelope_m=envelope,**kwargs)
    for envelope,allowance in ((None,(0.,0.)),((.082,.043),(-.001,0.)),((.082,.043),(0.,float("inf")))):
        with pytest.raises(ValueError,match="Stock fit allowances"):
            compare_startup_profiles([0.]*6,"j3_elbow",1.,layout_profiles_m=options,layout_stock_envelope_m=envelope,
                                     layout_stock_oversize_m=allowance,**kwargs)
    assert "undersize_case" not in light
    reduced=compare_startup_profiles([0.]*6,"j3_elbow",1.,layout_profiles_m=options[:1],
        layout_stock_undersize_m=(.001,.001),layout_stock_envelope_m=(.076,.043),
        **(kwargs|{"attachment_layouts":kwargs["attachment_layouts"]|{"dry_probe":kwargs["attachment_layouts"]["probe"]}}))["comparisons"][0]
    reduced_row=reduced["candidates"][0]
    actual=reduced_row["undersize_case"]
    assert reduced["selected"]["outer_height_m"]==.076 and reduced_row["nominal_forearm_mass_kg"]==light["nominal_forearm_mass_kg"]
    standalone=compare_startup_profiles([0.]*6,"j3_elbow",1.,layout_profiles_m=[(.075,.042,.004,-.0002,.0002)],**kwargs)["comparisons"][0]["candidates"][0]
    for k in ("governing_startup_forearm_root_stress","governing_startup_tcp_bending","governing_startup_joint","nominal_forearm_mass_kg","passes"):
        assert actual[k]==standalone[k]
    assert actual["nominal_forearm_mass_kg"]<light["nominal_forearm_mass_kg"] and reduced_row["stock_envelope"]["outer_height_headroom_m"]==0.
    assert "undersize_corners" not in reduced_row
    expanded=compare_startup_profiles([0.]*6,"j3_elbow",1.,layout_profiles_m=options[:1],
        layout_stock_undersize_m=(.001,.001),layout_stock_undersize_corners=True,**kwargs)["comparisons"][0]
    r=expanded["candidates"][0]
    corners=r["undersize_corners"]
    assert corners["both"]==actual and expanded["selected"] is not None
    assert [(corners[k]["outer_height_m"],corners[k]["outer_width_m"]) for k in ("height_only","width_only")]==[(.075,.043),(.076,.042)]
    for metric,field,key in (("bending","governing_startup_tcp_bending","headroom_m"),("stress","governing_startup_forearm_root_stress","headroom_pa")):
        result=r["governing_dimension_cases"][metric]
        independently_min=min(x[field][key] for x in [light,*corners.values()])
        assert result[key]==independently_min and result["unassessed_cases"]==[]
    from projects.manipulator.selection_csv import _candidate_rows
    csv_row=next(_candidate_rows(expanded))
    assert csv_row["dimension_stress_case"]==r["governing_dimension_cases"]["stress"]["case"]
    with pytest.raises(ValueError,match="require outer dimension losses"):
        compare_startup_profiles([0.]*6,"j3_elbow",1.,layout_profiles_m=options[:1],layout_stock_undersize_corners=True,**kwargs)
    import importlib
    module=importlib.import_module("projects.manipulator.startup_torque")
    import math
    tight_config=dict(layout_profiles_m=options[:1],layout_stock_undersize_corners=True,
                      layout_stock_undersize_m=(0.,0.),**(kwargs|{"limits_nm":[.001,1000.,1000.,1000.,1000.,1000.]}))
    result=compare_startup_profiles([0.]*6,"j3_elbow",1.,**tight_config)["comparisons"][0]
    stock=result["candidates"][0]
    witness=stock["governing_dimension_cases"]["joint"]
    assert witness["joint"].startswith("j1_") and witness["joint"]!=stock["governing_startup_joint"]["joint"]
    assert witness["headroom_nm"]==witness["rating_nm"]-witness["required_rating_nm"]
    for threshold,passes in [(witness["headroom_nm"],True),(math.nextafter(witness["headroom_nm"],math.inf),False)]:
        screened=compare_startup_profiles([0.]*6,"j3_elbow",1.,layout_stock_joint_headroom_nm=threshold,**tight_config)["comparisons"][0]
        assert (screened["selected"] is not None)==passes
        assert screened["candidates"][0]["joint_headroom_requirement"]["passes"]==passes
        if not passes:
            assert screened["candidates"][0]["rejection_reasons"][-1]["check"]=="stock_joint_headroom"
        csv_joint=next(_candidate_rows(screened))
        assert csv_joint["dimension_joint_joint"]==witness["joint"] and csv_joint["dimension_joint_wall_m"]==witness["wall_m"]
    for invalid in (-1.,float("nan"),True):
        with pytest.raises(ValueError,match="headroom must be finite"):
            compare_startup_profiles([0.]*6,"j3_elbow",1.,layout_stock_joint_headroom_nm=invalid,**tight_config)
    # Replay each load separately. Every corner has a valid radial/axial
    # stock comparison; a large workpiece overloads an otherwise passing arm.
    for extra_mass in (0.,500.):
        request=compare_startup_profiles([0.]*6,"j3_elbow",1.,layout_extra_payload_kg=extra_mass,**tight_config)
        group=request["comparisons"][0]
        row=group["candidates"][0]
        payload=row["payload_cases"]
        assert payload["nominal"]["passes"] is True
        load=dict(kwargs["attachment_layout_loads"]["probe"],payload_kg=1.+extra_mass)
        direct=compare_startup_profiles([0.]*6,"j3_elbow",1.,
              **(tight_config|{"attachment_layout_loads":{"probe":load}}))["comparisons"][0]["candidates"][0]
        assert payload["high"]["governing_dimension_cases"]==direct["governing_dimension_cases"]
        sizing=row["required_startup_ratings_by_joint"]
        assert sizing["status"]=="assessed" and len(sizing["joints"])==6
        for axis,entry in sizing["joints"].items():
            expected=max(s["startup_rating_witnesses_by_joint"][axis]["required_rating_nm"]
                         for arm_case in (stock,direct) for s in (arm_case,*arm_case["undersize_corners"].values()))
            assert entry["required_installed_rating_nm"]==expected
            assert next(_candidate_rows(group))[axis+"_upgrade_nm"]==entry["upgrade_nm"]
        assert payload["high"]["passes"]==direct["passes"]==(extra_mass==0)
        assert (group["selected"] is not None)==(extra_mass==0)
        assert payload["high"]["payload_kg"]==1.+extra_mass and payload["high"]["payload_com_m"]==[0.]*3
        assert next(_candidate_rows(group))["high_payload_joint_headroom_nm"]==direct["governing_dimension_cases"]["joint"]["headroom_nm"]
    assert kwargs["attachment_layout_loads"]["probe"]["payload_kg"]==1.
    for invalid in (-1.,True,float("inf")):
        with pytest.raises(ValueError,match="Extra layout payload"):
            compare_startup_profiles([0.]*6,"j3_elbow",1.,layout_extra_payload_kg=invalid,**tight_config)
    def isolated_failure(pose,joint,acceleration,options,height,width,walls,losses,nominal):
        label="height_only" if losses[1]==0 else "width_only" if losses[0]==0 else "both"
        evidence=dict(corners[label])
        if label=="width_only":
            evidence.update(passes=False,rejection_reasons=[dict(check="startup_joint_output")])
        return evidence["outer_height_m"],evidence["outer_width_m"],{(0.,"probe",.004):evidence},{}
    with monkeypatch.context() as patch:
        patch.setattr(module,"_undersize_reaches",isolated_failure)
        rejected=compare_startup_profiles([0.]*6,"j3_elbow",1.,layout_profiles_m=options[:1],
            layout_stock_undersize_m=(.001,.001),layout_stock_undersize_corners=True,**kwargs)["comparisons"][0]
    assert rejected["selected"] is None
    assert rejected["candidates"][0]["rejection_reasons"][-1]["dimension_case"]=="width_only"
    broken=compare_startup_profiles([0.]*6,"j3_elbow",1.,layout_profiles_m=options[:1],
        layout_stock_undersize_m=(.075,.042),**kwargs)["comparisons"][0]
    assert broken["selected"] is None
    assert broken["candidates"][0]["undersize_case"]["rejection_reasons"][0]["check"]=="invalid_section"
    def height(row):
        return row["geometry"]["minimum_recovered_clearance"]["height_m"]
    assert height(light)-height(tall)==pytest.approx(.010)
    assert light["evaluated_walls_m"]==pytest.approx([.0038,.004,.0042])
    # The same stock qualifies at both endpoints, yet drops below the
    # plane between them. A two-interval grid adds the offending midpoint.
    qa=[0.,-2.,0.,0.,0.,0.]
    qb=[0.,-1.,0.,0.,0.,0.]
    def between(end,count,continuous=False,floor=-.425,errors=None,travel=False):
        result=compare_startup_profiles(qa,"j3_elbow",1.,layout_profiles_m=options[:1],
            layout_clearance_segments=[("primary",end,count)],require_continuous_layout_clearance=continuous,layout_tracking_error_rad=errors,size_layout_tracking_error_scale=continuous and errors is not None,check_layout_tracking_travel=travel,
            **(kwargs|{"additional_poses":{"home":qb},"tip_floor_height_m":floor}))
        return result["comparisons"][0]
    endpoints=between("home",1)
    assert endpoints["status"]=="selected"
    coarse=between("home",1,True)
    assert coarse["status"]=="no_match"
    candidate=coarse["candidates"][0]
    assert candidate["rejection_reasons"]==[dict(check="continuous_inter_pose_floor",status="inconclusive")]
    screen=candidate["geometry"]["inter_pose_floor"]
    assert screen["status"]=="sampled_clear" and screen["segments"][0]["continuous_bound"]["lower_height_m"]<=-.45
    refined=between("home",2,True)["candidates"][0]["geometry"]["inter_pose_floor"]
    assert refined["continuous_status"]=="sampled_violation"
    safe=between("home",8,True,-.46)
    assert safe["status"]=="selected"
    assessment=safe["candidates"][0]["geometry"]["inter_pose_floor"]["segments"][0]["continuous_bound"]
    assert assessment["status"]=="bounded_clear" and -.46<=assessment["lower_height_m"]<=-.45
    assert assessment["interpolation_error_m"]==pytest.approx(assessment["radius_bound_m"]/512)
    yaw_only=between("home",8,True,-.46,[4.,0.,0.,0.,0.,0.])
    screen=yaw_only["candidates"][0]["geometry"]["inter_pose_floor"]
    assert screen["tracking_status"]=="bounded_clear" and screen["tracking_allowance"]["total_height_loss_bound_m"]==0.
    assert screen["segments"][0]["tracking_bound"]["lower_height_m"]==assessment["lower_height_m"]
    overtravel=between("home",8,True,-.46,[4.,0.,0.,0.,0.,0.],True)["candidates"][0]
    assert not overtravel["passes"] and overtravel["rejection_reasons"]==[dict(check="tracking_joint_travel",status="travel_violation")]
    assert overtravel["geometry"]["inter_pose_floor"]["tracking_scale_sizing"]["maximum_scale"]==1.
    assert overtravel["geometry"]["tracking_joint_travel"]["counterexample"]["joint"]=="j1_base_yaw"
    only_travel=between("home",8,False,-.46,[0.]*6,True)["candidates"][0]
    assert only_travel["passes"] and only_travel["geometry"]["tracking_joint_travel"]["status"]=="bounded_clear"
    assert "continuous_status" not in only_travel["geometry"]["inter_pose_floor"]
    uncertain=between("home",8,True,-.46,[0.,.05,0.,0.,0.,0.])["candidates"][0]
    assert not uncertain["passes"] and uncertain["rejection_reasons"]==[dict(check="tracking_inter_pose_floor",status="inconclusive")]
    assert uncertain["geometry"]["inter_pose_floor"]["continuous_status"]=="bounded_clear"
    sizing=uncertain["geometry"]["inter_pose_floor"]["tracking_scale_sizing"]
    assert sizing["status"]=="limited" and 0<sizing["maximum_scale"]<1
    replay=between("home",8,True,-.46,list(sizing["scaled_max_abs_errors_rad"].values()))
    assert replay["status"]=="selected"
    assert replay["candidates"][0]["geometry"]["inter_pose_floor"]["segments"][0]["tracking_bound"]["lower_height_m"]==sizing["replay_lower_height_m"]
    assert screen["tracking_scale_sizing"]["maximum_scale"]==1.
    unresolved=between("unknown",2,True,-.46,[0.]*6)["candidates"][0]["geometry"]["inter_pose_floor"]
    assert unresolved["tracking_scale_sizing"]["status"]=="unassessed"
    assert unresolved["tracking_scale_sizing"]["maximum_scale"] is None
    for bad_errors in ([0.]*5,[0.]*5+[-1.],[float("nan")]*6):
        with pytest.raises(ValueError,match="six finite"):
            between("home",8,True,-.46,bad_errors)
    midpoint=between("home",2)
    assert midpoint["status"]=="no_match"
    candidate=midpoint["candidates"][0]
    assert candidate["geometry"]["status"]=="feasible"
    assert candidate["rejection_reasons"]==[dict(check="sampled_inter_pose_floor",status="sampled_violation")]
    segment,=candidate["geometry"]["inter_pose_floor"]["segments"]
    assert segment["minimum"]["fraction"]==.5 and segment["minimum"]["headroom_m"]<0
    missing=between("unknown",2)["candidates"][0]["geometry"]["inter_pose_floor"]
    assert missing["status"]=="unassessed" and missing["segments"][0]["unavailable_poses"]==["unknown"]
    with pytest.raises(ValueError,match="positive integer"):
        between("home",0)
    folded=[0.,0.,3.,0.,0.,0.]
    base=dict(kwargs,additional_poses={"folded":folded},layout_clearance_segments=[("primary","folded",8)])
    hit=compare_startup_profiles([0.]*6,"j3_elbow",1.,layout_profiles_m=options[:1],
                                 layout_interference_pairs=[("upper_arm","wrist_roll_body")],**base)
    rejected=hit["comparisons"][0]["candidates"][0]
    assert not rejected["passes"] and rejected["rejection_reasons"]==[
        dict(check="sampled_self_interference",status="envelope_overlap")]
    assert rejected["geometry"]["sampled_self_interference"]["governing"]["sample"]==8
    compare=dict(base,additional_poses={"folded":[0.,0.,2.65,0.,0.,0.]},layout_clearance_segments=[("primary","folded",1)])
    coarse=compare_startup_profiles([0.]*6,"j3_elbow",1.,layout_profiles_m=options[:1],
        layout_interference_pairs=[("upper_arm","wrist_roll_body")],require_continuous_layout_separation=True,**compare)
    candidate=coarse["comparisons"][0]["candidates"][0]
    assert candidate["geometry"]["sampled_self_interference"]["status"]=="sampled_clear"
    assert candidate["rejection_reasons"]==[dict(check="continuous_self_interference",status="inconclusive")]
    robust=compare_startup_profiles([0.]*6,"j3_elbow",1.,layout_profiles_m=options[:1],
        layout_interference_pairs=[("upper_arm","wrist_roll_body")],require_tracking_layout_separation=True,
        layout_tracking_error_rad=[0.,0.,.4,0.,0.,0.],**(compare|{"layout_clearance_segments":[("primary","folded",64)]}))
    row=robust["comparisons"][0]["candidates"][0]
    assert row["rejection_reasons"]==[dict(check="tracking_self_interference",status="inconclusive")]
    assert row["geometry"]["sampled_self_interference"]["continuous_separation"]["status"]=="bounded_clear"
    assert "continuous_status" not in row["geometry"]["inter_pose_floor"]
    short=compare_startup_profiles([0.]*6,"j3_elbow",1.,layout_profiles_m=options[:1],
        layout_interference_pairs=[("upper_arm","tool_flange")],require_continuous_layout_separation=True,
        minimum_layout_separation_m=1.,**compare)
    c=short["comparisons"][0]["candidates"][0]
    assert c["rejection_reasons"]==[dict(check="continuous_self_interference",status="sampled_clearance_violation")]
    with pytest.raises(ValueError,match="finite nonnegative distance"):
        compare_startup_profiles([0.]*6,"j3_elbow",1.,layout_profiles_m=options[:1],
            layout_interference_pairs=[("upper_arm","tool_flange")],minimum_layout_separation_m=-.01,**compare)
    attached=compare_startup_profiles([0.]*6,"j3_elbow",1.,layout_profiles_m=options[:1],
        layout_attachment_interference_pairs=[("point","forearm")],require_continuous_layout_separation=True,
        minimum_layout_separation_m=1.,**compare)
    attachment=attached["comparisons"][0]["candidates"][0]
    assert not attachment["passes"]
    assert attachment["geometry"]["sampled_self_interference"]["requested_pairs"]==[["attachment:point","forearm"]]
    grasp_options=dict(layout_attachment_interference_pairs=[("point","forearm")],minimum_layout_separation_m=.001)
    slipped=compare_startup_profiles([0.]*6,"j3_elbow",1.,layout_profiles_m=options[:1],
        layout_grasp_uncertainties=[("point",1.,0.)],**grasp_options,**compare)
    slipped=slipped["comparisons"][0]["candidates"][0]
    assert slipped["geometry"]["sampled_self_interference"]["continuous_separation"]["status"]=="bounded_clear"
    assert slipped["rejection_reasons"]==[dict(check="grasp_self_interference",status="witnessed_grasp_shortfall")]
    for bad in ([("point",-.1,0.)],[("point",0.,float("nan"))],[("unknown",0.,0.)],[("point",0.,0.)]*2):
        with pytest.raises(ValueError,match="Grasp uncertainty"):
            compare_startup_profiles([0.]*6,"j3_elbow",1.,layout_profiles_m=options[:1],
                layout_grasp_uncertainties=bad,**grasp_options,**compare)
    for pivots in [[("unknown",0,0,0)],[("point",0,0,float("nan"))],[("point",0,0,0)]*2]:
        with pytest.raises(ValueError,match="grasp pivot"):
            compare_startup_profiles([0.]*6,"j3_elbow",1.,layout_profiles_m=options[:1],layout_grasp_pivots_m=pivots,
                layout_grasp_uncertainties=[("point",0.,0.)],**grasp_options,**compare)

    for axes in [[("unknown",1,0,0)],[("point",0,0,0)],[("point",0,float("nan"),0)],[("point",0,1,0)]*2]:
        with pytest.raises(ValueError,match="[Gg]rasp axis"):
            compare_startup_profiles([0.]*6,"j3_elbow",1.,layout_profiles_m=options[:1],layout_grasp_axes=axes,
                layout_grasp_uncertainties=[("point",0.,0.)],**grasp_options,**compare)
    for entries in [[("point",0,0,0)],[("point",.1,-.01,0)],[("point",.1,0,float("inf"))],
                    [("unknown",.1,0,0)],[("point",.1,0,0)]*2]:
        with pytest.raises(ValueError,match="Pin stations"):
            compare_startup_profiles([0.]*6,"j3_elbow",1.,layout_profiles_m=options[:1],layout_grasp_pin_stations_m=entries,
                layout_grasp_axes=[("point",0,1,0)],layout_grasp_uncertainties=[("point",0.,0.)],**grasp_options,**compare)
    with pytest.raises(ValueError,match="at least one declared station pair"):
        compare_startup_profiles([0.]*6,"j3_elbow",1.,layout_profiles_m=options[:1],require_layout_grasp_pin_stations=True,**compare)
    # This requested pair involves the forearm, so no terminal-link cone is available.
    gated=compare_startup_profiles([0.]*6,"j3_elbow",1.,layout_profiles_m=options[:1],require_layout_grasp_pin_stations=True,
        layout_grasp_pin_stations_m=[("point",.1,0.,0.)],layout_grasp_axes=[("point",0,1,0)],
        layout_grasp_uncertainties=[("point",0.,0.)],**grasp_options,**compare)
    group=gated["comparisons"][0]
    assert group["selected"] is None
    rejected=group["candidates"][0]
    assert not rejected["geometry"]["pin_station_qualification"]["passes"]
    assert dict(check="pin_station_clearance",attachment="point",basis="fixed_span",status="unassessed") in rejected["rejection_reasons"]
    for entries in [[("bad",.01)],[("point",float("nan"))],[("point",-.01)],[("point",.01)]*2]:
        with pytest.raises(ValueError,match="Pin span tolerance"):
            compare_startup_profiles([0.]*6,"j3_elbow",1.,layout_profiles_m=options[:1],layout_grasp_pin_span_tolerances_m=entries,
                layout_grasp_pin_stations_m=[("point",.1,.001,.001)],layout_grasp_axes=[("point",0,1,0)],
                layout_grasp_uncertainties=[("point",0.,0.)],**grasp_options,**compare)
    for entries in [[("bad",.01)],[("point",-.01)],[("point",float("nan"))],[("point",.01)]*2]:
        with pytest.raises(ValueError,match="Pin clearance reserve"):
            compare_startup_profiles([0.]*6,"j3_elbow",1.,layout_profiles_m=options[:1],layout_grasp_pin_clearance_reserves_m=entries,
                layout_grasp_pin_stations_m=[("point",.1,0.,0.)],layout_grasp_axes=[("point",0,1,0)],
                layout_grasp_uncertainties=[("point",0.,0.)],**grasp_options,**compare)
    for entries in [[("bad",.01)],[("point",0.)],[("point",float("inf"))],[("point",.01)]*2]:
        with pytest.raises(ValueError,match="Pin radius increment"):
            compare_startup_profiles([0.]*6,"j3_elbow",1.,layout_profiles_m=options[:1],layout_grasp_pin_radius_increments_m=entries,
                layout_grasp_pin_stations_m=[("point",.1,0.,0.)],layout_grasp_axes=[("point",0,1,0)],
                layout_grasp_uncertainties=[("point",0.,0.)],**grasp_options,**compare)
    with pytest.raises(ValueError,match="Unknown attachment"):
        compare_startup_profiles([0.]*6,"j3_elbow",1.,layout_profiles_m=options[:1],
            layout_attachment_interference_pairs=[("unknown","forearm")],**compare)
    with pytest.raises(ValueError,match="nonadjacent"):
        compare_startup_profiles([0.]*6,"j3_elbow",1.,layout_profiles_m=options[:1],
                                 layout_interference_pairs=[("upper_arm","forearm")],**base)
    with pytest.raises(ValueError,match="distinct nominal"):
        compare_startup_profiles([0.]*6,"j3_elbow",1.,layout_profiles_m=options+options,**kwargs)

def test_joint_tracking_chords_bound_real_corner_drops_and_saturate_at_pi():
    from itertools import product
    import numpy as np
    from core.assembly import forward_kinematics,gravity_vector
    from projects.manipulator.endpoint_floor_ik import _floor_groups,_tracking_height_loss
    from projects.manipulator.startup_torque import _link_corners
    arm=build_arm()
    groups=_floor_groups(_link_corners(arm,["forearm","tool_flange"]),{"fixture":[(.12,-.07,.08)]})
    errors=np.array([.01,.02,.03,.04,.05,4.])
    bounds=_tracking_height_loss(arm,groups,errors)
    distal=bounds["by_joint"]["j6_tool_roll"]
    assert distal["radius_bound_m"]==pytest.approx(np.hypot(.07,.08))
    assert distal["height_loss_bound_m"]==pytest.approx(2*np.hypot(.07,.08))
    def heights(q):
        pose=forward_kinematics(arm,q)
        frames=[pose.link_transforms[link] if link else pose.tool for _,_,link,_ in groups]
        return np.concatenate([(pts@frame[:3,:3].T+frame[:3,3])@-gravity_vector(1.)
                               for frame,(_,_,_,pts) in zip(frames,groups)])
    q=np.array([0,.4,-1.2,.2,.5,.3])
    ref=heights(q)
    for signs in product((-1,1),repeat=6):
        assert np.max(ref-heights(q+errors*signs))<=bounds["total_height_loss_bound_m"]

def test_tracking_scale_limiting_segment_and_next_larger_factor():
    from fractions import Fraction
    import math
    from projects.manipulator.endpoint_floor_ik import _tracking_scale_sizing
    rows={"shoulder":dict(max_abs_error_rad=.015,radius_bound_m=.7,vertical_projection_bound=1.)}
    def segment(end,lower):
        return dict(start="home",end=end,intervals=20,continuous_bound=dict(status="bounded_clear",lower_height_m=lower))
    report=dict(segments=[segment("far",.011),segment("near",.006)],required_height_m=.005,
                continuous_status="bounded_clear",tracking_status="inconclusive",tracking_allowance=dict(by_joint=rows))
    result=_tracking_scale_sizing(report)
    assert result["minimum_nominal_segments"]==[dict(start="home",end="near",intervals=20)]
    def replay(scale):
        exact=Fraction(.015)*Fraction(scale)
        error=float(exact)
        if error<exact:
            error=math.nextafter(error,math.inf)
        loss=1.4*math.sin(error/2)
        return math.nextafter(.006-loss-64*math.ulp(1.)*loss,-math.inf)
    assert replay(result["maximum_scale"])>=.005
    assert replay(math.nextafter(result["maximum_scale"],1.))<.005
    report["continuous_status"]="sampled_violation"
    report["segments"][0]["continuous_bound"]["status"]="sampled_violation"
    assert _tracking_scale_sizing(report)["maximum_scale"] is None
    report["continuous_status"]="bounded_clear"
    report["segments"][0]["continuous_bound"]["status"]="bounded_clear"
    rows["shoulder"]["max_abs_error_rad"]=0.
    report["tracking_status"]="bounded_clear"
    assert _tracking_scale_sizing(report)["maximum_scale"]==1.


def test_selective_tracking_sizing_retains_fixed_errors_and_distinguishes_fixed_loss():
    from projects.manipulator.endpoint_floor_ik import _tracking_scale_sizing
    import math
    rows={name:dict(max_abs_error_rad=error,radius_bound_m=1.,vertical_projection_bound=1.)
          for name,error in zip(("shoulder","elbow","wrist"),(.012,.024,.002))}
    segment=dict(start="a",end="b",intervals=20,continuous_bound=dict(status="bounded_clear",lower_height_m=.016))
    report=dict(segments=[segment],required_height_m=.005,continuous_status="bounded_clear",
                tracking_status="inconclusive",tracking_allowance=dict(by_joint=rows))
    r=_tracking_scale_sizing(report,["shoulder","elbow"])
    assert r["fixed_joints"]==["wrist"] and r["scaled_max_abs_errors_rad"]["wrist"]==.002
    errors=r["scaled_max_abs_errors_rad"]
    assert errors["elbow"]==2*errors["shoulder"] and r["status"]=="limited"
    assert r["fixed_height_loss_bound_m"]==pytest.approx(2*math.sin(.001))
    assert sum(2*math.sin(e/2) for e in errors.values())<=.011
    assert r["replay_lower_height_m"]>=.005
    blocked=_tracking_scale_sizing(report,["shoulder"])
    assert blocked["status"]=="fixed_allowance_exceeds_budget" and blocked["maximum_scale"] is None
    assert blocked["fixed_only_headroom_m"]<0
    report["continuous_status"]=segment["continuous_bound"]["status"]="unassessed"
    assert _tracking_scale_sizing(report,["elbow"])["maximum_scale"] is None
    report["continuous_status"]=segment["continuous_bound"]["status"]="bounded_clear"
    rows["shoulder"]["max_abs_error_rad"]=rows["elbow"]["max_abs_error_rad"]=0.
    report["tracking_status"]="bounded_clear"
    assert _tracking_scale_sizing(report,["shoulder"])["maximum_scale"]==1.

def test_tracking_travel_boundary_witness_and_partially_missing_segment():
    import math
    from projects.manipulator.endpoint_floor_ik import tracking_joint_travel
    arm=build_arm()
    joint=arm.joint("j2_shoulder")
    joint.lower_limit=-1.
    joint.upper_limit=1.
    layout=dict(accepted_poses=["a","b"],endpoint_ik=dict(poses={
        "a":dict(solution_angles_rad=[0.,-.75,0.,0.,0.,0.]),
        "b":dict(solution_angles_rad=[0.,.625,0.,0.,0.,0.])}))
    def screen(error,end="b"):
        return tracking_joint_travel(arm,layout,[("a",end,1)],[0.,error,0.,0.,0.,0.])
    exact=screen(.25)
    assert exact["status"]=="bounded_clear" and exact["governing"]["headroom_rad"]==0.
    assert (exact["governing"]["endpoint"],exact["governing"]["limit_side"])==("start","lower")
    assert screen(math.nextafter(.25,1.))["counterexample"]["headroom_rad"]<0
    # Upper limit controls after interchanging the sign of the most extreme endpoint.
    layout["endpoint_ik"]["poses"]["a"]["solution_angles_rad"][1]=.75
    fail=screen(.375,"unknown")
    assert fail["status"]=="travel_violation" and fail["unassessed_segments"][0]["unavailable_poses"]==["unknown"]
    assert (fail["counterexample"]["signed_error_rad"],fail["counterexample"]["extreme_angle_rad"])==(.375,1.125)
    assert screen(.125,"unknown")["status"]=="unassessed"

def test_oriented_box_sat_face_touch_penetration_and_edge_cross_separation():
    import numpy as np
    from scipy.spatial.transform import Rotation
    from projects.manipulator.stock_interference import box_projection_margin
    center=np.zeros(3)
    axes=np.eye(3)
    half=np.array([1.,.1,.2])
    def screen(c,R):
        return box_projection_margin(center,axes,half,np.array(c),R,half)
    assert screen([2.,0,0],axes)["status"]=="contact_or_unresolved"
    assert screen([1.99,0,0],axes)["status"]=="envelope_overlap"
    assert screen([2.01,0,0],axes)["projection_margin_m"]==pytest.approx(.01)
    # Every face normal overlaps here. Only an edge-cross-edge axis separates the boxes.
    rot=Rotation.from_rotvec([.751938581,.311484341,-1.908267898]).as_matrix()
    c=np.array([-.700940797,.464778158,-.731177341])
    directions=np.vstack((axes,rot.T))
    assert max(abs(directions@c)-abs(directions)@half-abs(directions@rot)@half)<-.14
    assert screen(c,rot)["projection_margin_m"]==pytest.approx(.4174663195)

def test_relative_box_motion_bound_replays_corners_in_proximal_frame():
    import numpy as np
    from core.assembly import forward_kinematics
    from projects.manipulator.startup_torque import _link_corners
    from projects.manipulator.stock_interference import sampled_self_interference
    arm=build_arm()
    a=np.array([-.7,-.5,0.,0.,.2,.1])
    b=np.array([.8,.7,2.5,.3,-.7,.5])
    pair=("wrist_roll_body","upper_arm")
    def check(end,n):
        layout=dict(accepted_poses=["a","b"],endpoint_ik=dict(poses={
            "a":dict(solution_angles_rad=a),"b":dict(solution_angles_rad=end)}))
        return sampled_self_interference(arm,layout,[("a","b",n)],[pair],continuous=True)
    result=check(b,64)["continuous_separation"]
    assert result["status"]=="bounded_clear"
    allowance=result["governing"]["max_relative_displacement_m"]
    assert set(result["governing"]["relative_joint_motion"])=={"j3_elbow","j4_wrist_roll"}
    corners=np.array(_link_corners(arm,["wrist_roll_body"])["wrist_roll_body"])
    def points(t):
        poses=forward_kinematics(arm,(1-t)*a+t*b).link_transforms
        frame=np.linalg.inv(poses["upper_arm"])@poses["wrist_roll_body"]
        return corners@frame[:3,:3].T+frame[:3,3]
    for k in range(64):
        mid=points((k+.5)/64)
        for index in (k,k+1):
            assert np.max(np.linalg.norm(mid-points(index/64),axis=1))<=allowance
    fixed=a.copy()
    fixed[:2]=b[:2]
    assert check(fixed,1)["continuous_separation"]["governing"]["max_relative_displacement_m"]==0.
    collision=b.copy()
    collision[2]=3.
    assert check(collision,1)["continuous_separation"]["status"]=="envelope_overlap"

def test_relative_tracking_chords_cancel_shared_motion_and_cover_relative_corners():
    import numpy as np
    from itertools import product
    from core.assembly import forward_kinematics
    from projects.manipulator.startup_torque import _link_corners
    from projects.manipulator.stock_interference import sampled_self_interference
    arm=build_arm()
    q=np.array([-.3,.4,-1.,.2,.5,.3])
    layout=dict(accepted_poses=["a","b"],endpoint_ik=dict(poses={
        name:dict(solution_angles_rad=q) for name in ("a","b")}))
    def check(errors):
        r=sampled_self_interference(arm,layout,[("a","b",1)],[("base_column","forearm")],tracking_errors=errors)
        return r["tracking_separation"]["governing"]
    common=check([2.,0.,0.,2.,2.,2.])
    assert common["tracking_displacement_bound_m"]==0. and common["signed_separation_bound_m"]==common["nominal_signed_bound_m"]
    errors=np.array([.2,.03,.04,.2,.2,.2])
    bound=check(errors)
    assert set(bound["relative_joint_errors"])=={"j2_shoulder","j3_elbow"}
    corners=np.array(_link_corners(arm,["forearm"])["forearm"])
    def points(angles):
        frames=forward_kinematics(arm,angles).link_transforms
        transform=np.linalg.inv(frames["base_column"])@frames["forearm"]
        return corners@transform[:3,:3].T+transform[:3,3]
    ref=points(q)
    for signs in product((-1,1),repeat=6):
        assert np.max(np.linalg.norm(points(q+errors*signs)-ref,axis=1))<=bound["tracking_displacement_bound_m"]

def test_minimum_box_gap_equality_inconclusive_and_feasible_distance_witness():
    import math
    import numpy as np
    from projects.manipulator.stock_interference import _point_pair_witness,sampled_self_interference
    arm=build_arm()
    q=[0.,.2,-.6,0.,0.,0.]
    layout=dict(accepted_poses=["a","b"],endpoint_ik=dict(poses={p:dict(solution_angles_rad=q) for p in ("a","b")}))
    def assess(target):
        return sampled_self_interference(arm,layout,[("a","b",1)],[("base_column","forearm")],
                            continuous=True,minimum_distance_m=target)["continuous_separation"]
    lower=assess(.000001)["governing"]["lower_distance_m"]
    assert lower>0 and assess(0.)["status"]=="bounded_clear"
    result=assess(lower)
    assert result["requirement_headroom_m"]==0. and result["status"]=="bounded_clear"
    assert assess(math.nextafter(lower,math.inf))["status"]=="inconclusive"
    failure=assess(1.)
    witness=failure["sampled_shortfall_witness"]
    assert failure["status"]=="sampled_clearance_violation" and witness["upper_distance_m"]<1.
    assert math.dist(witness["point_a_base_m"],witness["point_b_base_m"])==pytest.approx(witness["point_distance_m"])
    # For two diagonally offset unit boxes the SAT gap is 1, but the actual
    # vertex-to-face witness distance is sqrt(2). A lower bound alone cannot prove failure.
    eye=np.eye(3); half=np.full(3,.5)
    pts=_point_pair_witness((np.zeros(3),eye,half),(np.array([2.,2.,0.]),eye,half))
    assert pts["point_distance_m"]==pytest.approx(math.sqrt(2.))


def test_point_direction_projects_whole_boxes_and_never_uses_pair_distance_as_lower_bound():
    import numpy as np
    from projects.manipulator.stock_interference import box_projection_margin,_point_pair_witness,_support_gap_witness
    axes=np.eye(3)
    half=np.full(3,.5)
    a=(np.zeros(3),axes,half)
    b=(np.array([2.,2.,0.]),axes,half)
    sat=box_projection_margin(*a,*b)
    accurate=_point_pair_witness(a,b)
    improved=_support_gap_witness(a,b,accurate,sat)
    assert sat["projection_margin_m"]==1. and improved["projection_margin_m"]==pytest.approx(np.sqrt(2.))
    assert improved["projection_source"]=="point_pair_direction"
    # These feasible points are far apart in X. Their direction is useful only
    # insofar as the projections of the entire two boxes are disjoint.
    suboptimal=dict(point_a_base_m=[-.5,.5,0.],point_b_base_m=[2.5,1.5,0.],point_distance_m=np.sqrt(10.))
    lower=_support_gap_witness(a,b,suboptimal,sat)
    assert lower["projection_margin_m"]==pytest.approx(4/np.sqrt(10.))
    assert lower["projection_margin_m"]<np.sqrt(2.)<suboptimal["point_distance_m"]
    touching=(np.ones(3),axes,half)
    witness=_point_pair_witness(a,touching)
    assert witness["point_distance_m"]==0.
    assert _support_gap_witness(a,touching,witness,box_projection_margin(*a,*touching))["projection_source"]=="sat"

def test_attachment_stock_distance_and_chords_use_offset_and_shared_tip_motion():
    import numpy as np
    from itertools import product
    from core.assembly import forward_kinematics
    from projects.manipulator.stock_interference import sampled_self_interference
    arm=build_arm()
    q=np.array([.4,.1,-.8,.6,.5,.3])
    layout=dict(accepted_poses=["a","b"],endpoint_ik=dict(poses={p:dict(solution_angles_rad=q) for p in ("a","b")}))
    size=np.array([.08,.08,.08])
    def screen(center,link,errors):
        boxes={"piece":dict(center_tool_m=center,size_tool_m=size)}
        r=sampled_self_interference(arm,layout,[("a","b",1)],[("attachment:piece",link)],
                                    attachment_boxes=boxes,tracking_errors=errors,minimum_distance_m=.001)
        return r["tracking_separation"]
    tip=arm.tip_link()
    width=tip.genome.section.outer_width_m
    fixed=screen([-(tip.length_m/2+arm.tool_offset_m),0.,.2],tip.name,[1.]*6)
    bound=fixed["governing"]
    assert fixed["status"]=="bounded_clear"
    assert bound["tracking_displacement_bound_m"]==0. and bound["relative_joint_errors"]=={}
    assert bound["lower_distance_m"]==pytest.approx(.2-.04-width/2,abs=1e-12)
    center=np.array([.01,.061,0.])
    errors=np.array([.01,.02,.03,.04,.05,.06])
    bound=screen(center,"forearm",errors)["governing"]
    assert set(bound["relative_joint_errors"])=={"j4_wrist_roll","j5_wrist_pitch","j6_tool_roll"}
    corners=center+size/2*np.array(list(product((-1.,1.),repeat=3)))
    def points(q):
        p=forward_kinematics(arm,q)
        f=np.linalg.inv(p.link_transforms["forearm"])@p.tool
        return corners@f[:3,:3].T+f[:3,3]
    ref=points(q)
    for signs in product((-1,1),repeat=6):
        assert np.max(np.linalg.norm(points(q+errors*signs)-ref,axis=1))<=bound["tracking_displacement_bound_m"]

def test_grasp_uncertainty_uses_centered_box_radius_and_combines_after_joint_tracking():
    import math
    import numpy as np
    from scipy.spatial.transform import Rotation
    from projects.manipulator.stock_interference import sampled_self_interference
    arm=build_arm()
    q=np.array([0.,.2,-.3,0.,.4,.1])
    layout=dict(accepted_poses=["a","b"],endpoint_ik=dict(poses={p:dict(solution_angles_rad=q) for p in ("a","b")}))
    center=np.array([.12,-.14,.08]);half=np.array([.04,.02,.01])
    boxes={"piece":dict(center_tool_m=center,size_tool_m=2*half)}
    def screen(translation,angle):
        return sampled_self_interference(arm,layout,[("a","b",8)],[("attachment:piece","forearm")],
            tracking_errors=[.001]*6,attachment_boxes=boxes,grasp_uncertainties={"piece":(translation,angle)})
    zero=screen(0.,0.)
    nominal=zero["tracking_separation"]["governing"]
    assert zero["grasp_separation"]["governing"]["signed_separation_bound_m"]==nominal["signed_separation_bound_m"]
    robust=screen(.0003,.05)["grasp_separation"]["governing"]
    loss=robust["grasp_displacement_bound_m"]
    assert loss==pytest.approx(.0003+2*np.linalg.norm(half)*math.sin(.025))
    assert robust["signed_separation_bound_m"]==pytest.approx(nominal["signed_separation_bound_m"]-loss)
    # Rotate about the box center on an axis perpendicular to its farthest corner.
    axis=np.cross(half,[0,0,1]);axis/=np.linalg.norm(axis)
    rotated=center+Rotation.from_rotvec(axis*.05).apply(half)
    diff=rotated-(center+half)
    perturbed=rotated+.0003*diff/np.linalg.norm(diff)
    assert np.linalg.norm(perturbed-(center+half))==pytest.approx(loss)
    assert screen(0.,4.)["grasp_separation"]["governing"]["grasp_displacement_bound_m"]==pytest.approx(2*np.linalg.norm(half))

def test_constructed_grasp_shortfall_replays_feasible_points_and_admitted_errors():
    import math
    import numpy as np
    from scipy.spatial.transform import Rotation
    from core.assembly import forward_kinematics
    from projects.manipulator.stock_interference import sampled_self_interference
    from projects.manipulator.arm import starting_sections
    arm=build_arm(starting_sections()|{"tool_flange":Section(.032,.032,.004)})
    q=np.array([.21,.2,-.8,.31,.4,.11])
    layout=dict(accepted_poses=["a","b"],endpoint_ik=dict(poses={p:dict(solution_angles_rad=q) for p in ("a","b")}))
    boxes={"piece":dict(center_tool_m=[.01,.061,0.],size_tool_m=[.08]*3)}
    def screen(angle,shift=.0005,pivot=None,axis=None,station=None,tolerance=None,reserve=None,increment=None):
        return sampled_self_interference(arm,layout,[("a","b",1)],[("attachment:piece","tool_flange")],
            attachment_boxes=boxes,tracking_errors=[.001]*6,grasp_uncertainties={"piece":(shift,angle)},minimum_distance_m=.004,
            grasp_pivots_m={"piece":pivot} if pivot is not None else None,
            grasp_axes={"piece":axis} if axis is not None else None,
            grasp_pin_stations_m={"piece":station} if station is not None else None,
            grasp_pin_span_tolerances_m={"piece":tolerance} if tolerance is not None else None,
            grasp_pin_clearance_reserves_m={"piece":reserve} if reserve is not None else None,
            grasp_pin_radius_increments_m={"piece":increment} if increment is not None else None,
            size_grasp_rotation=True,size_grasp_translation=True,size_grasp_scale=True,size_grasp_axis_cone=axis is not None)
    unresolved=screen(.0075)["grasp_separation"]
    assert unresolved["status"]=="inconclusive" and unresolved["grasp_shortfall_witness"] is None
    result=screen(.015)
    assert result["continuous_separation"]["status"]==result["tracking_separation"]["status"]=="bounded_clear"
    g=result["grasp_separation"]
    assert g["status"]=="witnessed_grasp_shortfall" and g["sampled_shortfall_witness"] is None
    w=g["grasp_shortfall_witness"]
    assert math.hypot(*w["translation_tool_m"])<=.0005 and abs(w["signed_rotation_rad"])<=.015
    ac=np.array(w["attachment_point_from_box_center_m"])
    assert (abs(ac)<=.04).all()
    p=forward_kinematics(arm,q)
    transformed=Rotation.from_rotvec(np.array(w["rotation_axis_tool"])*w["signed_rotation_rad"]).apply(ac)
    att_world=p.tool[:3,3]+p.tool[:3,:3]@(np.array([.01,.061,0.])+w["translation_tool_m"]+transformed)
    flange=arm.link("tool_flange")
    lc=np.array(w["link_point_local_m"])
    assert 0<=lc[0]<=flange.length_m and (abs(lc[1:])<=.016).all()
    frame=p.link_transforms["tool_flange"]
    link_world=frame[:3,3]+frame[:3,:3]@lc
    distance=math.dist(att_world,link_world)
    assert distance==pytest.approx(.0039045224,abs=1e-9)
    assert distance<=w["upper_distance_m"]<.004 and w["confirmed_shortfall_m"]==pytest.approx(.004-distance,abs=1e-12)

    sizing=result["grasp_rotation_sizing"]["piece"]
    assert sizing["status"]=="limited" and sizing["maximum_rotation_rad"]==pytest.approx(.0072169,rel=2e-4)
    assert screen(sizing["maximum_rotation_rad"])["grasp_separation"]["status"]=="bounded_clear"
    assert screen(math.nextafter(sizing["maximum_rotation_rad"],math.inf))["grasp_separation"]["status"]=="inconclusive"

    blocked=result["grasp_translation_sizing"]["piece"]
    assert blocked["status"]=="fixed_rotation_exceeds_budget" and blocked["maximum_translation_m"] is None
    sized=screen(.01)["grasp_translation_sizing"]["piece"]
    cap=sized["maximum_translation_m"]
    assert sized["status"]=="limited" and cap==pytest.approx(.001-2*.04*math.sqrt(3)*math.sin(.005),abs=1e-12)
    assert screen(.01,cap)["grasp_separation"]["status"]=="bounded_clear"
    assert screen(.01,math.nextafter(cap,math.inf))["grasp_separation"]["status"]!="bounded_clear"
    assert screen(0.,0.)["grasp_translation_sizing"]["piece"]["status"]=="full_request"

    joint=result["grasp_scale_sizing"]["piece"]
    scale=joint["maximum_scale"]
    assert joint["status"]=="limited" and 0<scale<1
    assert (joint["supported_translation_m"],joint["supported_rotation_rad"])==(.0005*scale,.015*scale)
    loss=.0005*scale+2*.04*math.sqrt(3)*math.sin(.015*scale/2)
    assert .005-loss==pytest.approx(.004,abs=1e-12)
    assert screen(.015*scale,.0005*scale)["grasp_separation"]["status"]=="bounded_clear"
    over=math.nextafter(scale,math.inf)
    assert screen(.015*over,.0005*over)["grasp_separation"]["status"]!="bounded_clear"
    assert screen(0.,0.)["grasp_scale_sizing"]["piece"]["maximum_scale"]==1.

    center=np.array([.01,.061,0.])
    assert screen(.015,pivot=center)["grasp_scale_sizing"]==result["grasp_scale_sizing"]
    assert screen(.015,pivot=[0.,0.,0.])["grasp_separation"]["status"]=="inconclusive"
    pivot=np.array([.12,.061,0.])
    off_center=screen(.015,pivot=pivot)
    scale_info=off_center["grasp_scale_sizing"]["piece"]
    from itertools import product
    corners=center+.04*np.array(list(product([-1.,1.],repeat=3)))
    assert scale_info["corner_radius_m"]==pytest.approx(max(np.linalg.norm(c-pivot) for c in corners))
    assert scale_info["maximum_scale"]<scale
    assert off_center["grasp_separation"]["status"]=="witnessed_grasp_shortfall"
    rotated=off_center["grasp_separation"]["grasp_shortfall_witness"]
    assert rotated["rotation_pivot_tool_m"]==pivot.tolist()
    R=Rotation.from_rotvec(np.array(rotated["rotation_axis_tool"])*rotated["signed_rotation_rad"])
    a=pivot+R.apply(center+np.array(rotated["attachment_point_from_box_center_m"])-pivot)+rotated["translation_tool_m"]
    b=frame[:3,3]+frame[:3,:3]@rotated["link_point_local_m"]
    assert a==pytest.approx(rotated["attachment_point_tool_m"])
    assert math.dist(p.tool[:3,3]+p.tool[:3,:3]@a,b)==pytest.approx(rotated["point_distance_m"],abs=1e-12)
    assert screen(scale_info["supported_rotation_rad"],scale_info["supported_translation_m"],pivot)["grasp_separation"]["status"]=="bounded_clear"

    about_y=screen(.015,pivot=pivot,axis=[0.,-3.,0.])
    assert about_y["grasp_separation"]["status"]=="bounded_clear"
    assert about_y["grasp_scale_sizing"]["piece"]["maximum_scale"]==1.
    assert about_y["grasp_separation"]["governing"]["lower_distance_m"]==pytest.approx(.0045,abs=1e-12)
    at_pi=screen(math.pi,pivot=pivot,axis=[0.,1.,0.])
    assert at_pi["grasp_rotation_sizing"]["piece"]["maximum_rotation_rad"]==math.pi
    assert at_pi["grasp_separation"]["status"]=="bounded_clear"
    overshift=screen(.015,.0011,pivot,[0.,1.,0.])
    assert overshift["grasp_axis_cone_sizing"]["piece"]["status"]=="aligned_projection_insufficient"
    assert overshift["grasp_separation"]["status"]=="witnessed_grasp_shortfall"
    assert overshift["grasp_translation_sizing"]["piece"]["maximum_translation_m"]==pytest.approx(.001,abs=1e-12)
    movable=sampled_self_interference(arm,layout,[("a","b",1)],[("attachment:piece","forearm")],
        attachment_boxes=boxes,grasp_uncertainties={"piece":(.0005,.015)},grasp_axes={"piece":[0,1,0]},minimum_distance_m=.004,size_grasp_axis_cone=True)
    assert movable["grasp_axis_cone_sizing"]["piece"]["status"]=="unassessed"
    assert "pin_projection_gap_m" not in movable["grasp_separation"]["governing"]
    cone=about_y["grasp_axis_cone_sizing"]["piece"]
    angle=cone["maximum_half_angle_rad"]
    assert 0<angle<.01 and cone["status"]=="limited" and cone["replay_lower_distance_m"]>=.004
    # Independent 64 vertex pairs in tool coordinates. Extreme projection
    # onto a tilted axis uses a transverse direction opposite the difference.
    signs=np.array(list(product([-1.,1.],repeat=3)))
    part=center+.04*signs
    flange_corners=np.column_stack(((signs[:,0]-1)*flange.length_m/2,.016*signs[:,1],.016*signs[:,2]))
    differences=(part[:,None,:]-flange_corners[None,:,:]).reshape(-1,3)
    def exact_gap(beta):
        return min(v[1]*math.cos(beta)-math.hypot(v[0],v[2])*math.sin(beta) for v in differences)-.0005
    assert exact_gap(angle)==pytest.approx(.004,abs=1e-12)
    assert exact_gap(angle+1e-8)<.004
    def stations(span,a,b,tol,pin=(0.,1.,0.)):
        report=screen(.015,pivot=pivot,axis=pin,station=(span,a,b),tolerance=tol)
        return report["grasp_axis_cone_sizing"]["piece"]["pin_stations"]
    pair=stations(.102252,.00015,.00021,.00001)
    for view in (pair,pair["manufacturing_span"]):
        independent=exact_gap(view["worst_case_half_angle_upper_rad"])
        assert independent-1e-12<view["signed_projected_gap_lower_m"]<=independent
        assert view["clearance_headroom_m"]==view["clearance_lower_m"]-.004
    def reserved(span,reserve):
        return screen(.015,pivot=pivot,axis=(0.,1.,0.),station=(span,.00015,.00021),tolerance=.00001,reserve=reserve)
    full=reserved(.102262,.000001)
    assert full["grasp_separation"]["status"]=="bounded_clear"
    base=full["grasp_axis_cone_sizing"]["piece"]["pin_stations"]
    target=base["clearance_reserve"]
    assert base["manufacturing_span"]["proportional_radius_sizing"]["maximum_scale"]==1.
    factor=target["manufacturing_span"]["proportional_radius_sizing"]["maximum_scale"]
    assert 0<factor<target["proportional_radius_sizing"]["maximum_scale"]<1.
    scaled=screen(.015,pivot=pivot,axis=(0.,1.,0.),station=(.102262,.00015*factor,.00021*factor),
                  tolerance=.00001,reserve=.000001)
    assert scaled["grasp_axis_cone_sizing"]["piece"]["pin_stations"]["clearance_reserve"]["manufacturing_span"]["passes"]
    assert (target["manufacturing_span"]["individual_radius_sizing"]["b"]["maximum_radius_m"]<
            base["manufacturing_span"]["individual_radius_sizing"]["b"]["maximum_radius_m"])
    assert base["manufacturing_span"]["passes"] and not target["manufacturing_span"]["passes"]
    assert target["manufacturing_span"]["clearance_lower_m"]==base["manufacturing_span"]["clearance_lower_m"]
    assert target["manufacturing_span"]["clearance_headroom_m"]==pytest.approx(base["manufacturing_span"]["clearance_headroom_m"]-.000001)
    required_span=target["manufacturing_span"]["minimum_nominal_span_m"]
    def draw(step,a=.00015,b=.00021):
        r=screen(.015,pivot=pivot,axis=(0.,1.,0.),station=(.102262,a,b),tolerance=.00001,reserve=.000001,increment=step)
        return r["grasp_axis_cone_sizing"]["piece"]["pin_stations"]
    report=draw(.000001)
    nominal=report["drawing_radii"]
    assert (nominal["ticks_a"],nominal["ticks_b"])==(150,210)
    manufacturing=report["clearance_reserve"]["manufacturing_span"]
    rounded=manufacturing["drawing_radii"]
    assert not manufacturing["passes"] and rounded["usable"]
    assert (rounded["ticks_a"],rounded["ticks_b"])==(149,209)
    a,b=rounded["radius_a_m"],rounded["radius_b_m"]
    assert (a,b)==(.000149,.000209)
    assert rounded["installed_span_m"]==manufacturing["minimum_manufactured_span_m"]
    replay=draw(.000001,a,b)["clearance_reserve"]["manufacturing_span"]
    assert replay["passes"] and rounded["clearance_headroom_m"]==replay["clearance_headroom_m"]
    assert rounded["worst_case_half_angle_upper_rad"]==replay["worst_case_half_angle_upper_rad"]
    coarse=draw(.0002)["clearance_reserve"]["manufacturing_span"]["drawing_radii"]
    assert not coarse["usable"] and coarse["status"]=="rounded_to_zero" and coarse["zeroed_stations"]==["a"]
    assert coarse["clearance_passes"]
    assert draw(.000001,0.,.00021)["drawing_radii"]["usable"]
    for label,expected in [("a",(.000149,.00021)),("b",(.00015,.000209))]:
        alt=rounded["one_sided"][label]
        assert alt["usable"] and (alt["radius_a_m"],alt["radius_b_m"])==expected
        assert alt["ticks_b" if label=="a" else "ticks_a"] is None
        confirmed=draw(.000001,*expected)["clearance_reserve"]["manufacturing_span"]
        assert confirmed["passes"] and confirmed["clearance_headroom_m"]==alt["clearance_headroom_m"]
    off_grid=draw(.000001,.0001405,.0001904)["drawing_radii"]["one_sided"]["b"]
    assert off_grid["radius_a_m"]==.0001405 and off_grid["radius_b_m"]==.000190
    blocked=draw(.000001,.0004,.0002)["drawing_radii"]["one_sided"]["b"]
    assert blocked["status"]=="fixed_radius_exceeds_cone" and not blocked["usable"]
    assert not blocked["fixed_only_replay"]["clearance_passes"] and blocked["fixed_only_replay"]["radius_b_m"]==0.
    assert not coarse["one_sided"]["a"]["usable"] and coarse["one_sided"]["a"]["zeroed_stations"]==["a"]
    def replay_span(span):
        r=reserved(span,.000001)["grasp_axis_cone_sizing"]["piece"]["pin_stations"]["clearance_reserve"]
        return r["manufacturing_span"]["passes"]
    assert replay_span(required_span) and not replay_span(math.nextafter(required_span,0.))
    zero=reserved(.102262,0.)["grasp_axis_cone_sizing"]["piece"]["pin_stations"]
    assert zero["manufacturing_span"]==zero["clearance_reserve"]["manufacturing_span"]
    assert pair["clearance_headroom_m"]>0>pair["manufacturing_span"]["clearance_headroom_m"]
    assert stations(.1,0.,0.,0.)["signed_projected_gap_lower_m"]==pytest.approx(.0045,abs=1e-12)
    assert stations(.1,.001,.001,.1)["manufacturing_span"]["clearance_lower_m"] is None
    overlap=stations(.00001,.1,.1,0.,pin=(1.,0.,0.))
    assert overlap["signed_projected_gap_lower_m"]<0 and overlap["clearance_headroom_m"]==-.004

    other=screen(math.pi,pivot=[0.,0.,0.],axis=[0.,1.,0.])["grasp_axis_cone_sizing"]["piece"]
    assert other["maximum_half_angle_rad"]==angle
    # A rotation around tool Y cannot change a point's tool Y clearance.
    assert about_y["grasp_separation"]["grasp_shortfall_witness"] is None
    about_z=screen(.015,pivot=pivot,axis=[0.,0.,-4.])
    witness=about_z["grasp_separation"]["grasp_shortfall_witness"]
    assert witness["rotation_axis_tool"]==[0.,0.,-1.] and witness["signed_rotation_rad"]<0.
    a=pivot+Rotation.from_rotvec(np.array(witness["rotation_axis_tool"])*witness["signed_rotation_rad"]).apply(
        center+np.array(witness["attachment_point_from_box_center_m"])-pivot)+witness["translation_tool_m"]
    assert a==pytest.approx(witness["attachment_point_tool_m"]) and witness["upper_distance_m"]<.004
    direction=np.array([3.,4.,0.])
    unit=direction/5.
    slanted=screen(.015,pivot=pivot,axis=direction)["grasp_scale_sizing"]["piece"]
    assert slanted["rotation_axis_tool"]==pytest.approx(unit)
    expected=max(np.linalg.norm((c-pivot)-unit*np.dot(c-pivot,unit)) for c in corners)
    assert slanted["corner_radius_m"]==pytest.approx(expected)
    assert slanted["maximum_scale"]>scale_info["maximum_scale"]
    assert screen(slanted["supported_rotation_rad"],slanted["supported_translation_m"],pivot,direction)["grasp_separation"]["status"]=="bounded_clear"


def test_inverse_grasp_rotation_uses_all_and_only_attachment_cases():
    from projects.manipulator.stock_interference import _size_grasp_tolerance
    limits={"piece":(.0005,.015),"probe":(.003,.1)}
    def case(name,link,end,bound):
        return dict(grasp=dict(attachment=name,corner_radius_m=.07),pair=["attachment:"+name,link],start="home",
                    end=end,intervals=5,limiting_sample=dict(sample=4),pre_grasp_signed_bound_m=bound)
    rows=[case("piece","wrist","near",.01),case("piece","flange","far",.005),
          case("probe","forearm","near",.006)]
    solved=_size_grasp_tolerance(limits,rows,.004,[],{})
    assert solved["piece"]["limiting_pair"]==["attachment:piece","flange"] and solved["piece"]["end"]=="far"
    assert solved["probe"]["status"]=="fixed_translation_exceeds_budget" and solved["probe"]["maximum_rotation_rad"] is None
    assert solved["probe"]["fixed_only_headroom_m"]<0
    rows[0]["pre_grasp_signed_bound_m"]=.003
    assert _size_grasp_tolerance(limits,rows,.004,[],{})["piece"]["status"]=="pre_grasp_clearance_not_supported"
    missing=[dict(start="home",end="missing",unavailable_poses=["missing"])]
    assert _size_grasp_tolerance(limits,[],.004,missing,{})["piece"]["status"]=="unassessed"
    stalled=_size_grasp_tolerance({"piece":(0.,0.)},rows[:1],.002,[],{})["piece"]
    assert stalled["maximum_rotation_rad"]==0. and stalled["status"]=="full_request"

    scaled=_size_grasp_tolerance(limits,rows,.004,[],{},dimension="scale")
    assert scaled["piece"]["maximum_scale"] is None and scaled["probe"]["maximum_scale"]>0
    assert _size_grasp_tolerance(limits,[],.004,missing,{},dimension="scale")["probe"]["status"]=="unassessed"

def test_grasp_sizing_rechecks_each_constraint_as_directional_bounds_switch():
    from projects.manipulator.stock_interference import _size_grasp_tolerance
    import math
    base=dict(grasp=dict(attachment="part",corner_radius_m=.1),start="a",end="b",
              intervals=10,limiting_sample=dict(sample=3))
    fixed=dict(base,pair=["attachment:part","tip"],pre_grasp_signed_bound_m=.005,pin_projection_gap_m=.005)
    moving=dict(base,pair=["attachment:part","forearm"],pre_grasp_signed_bound_m=.006)
    report=_size_grasp_tolerance({"part":(0.,.03)},[fixed,moving],.004,[],{})["part"]
    assert report["limiting_pair"]==moving["pair"]
    assert report["maximum_rotation_rad"]==pytest.approx(2*math.asin(.002/.2))
    assert report["replay_lower_distance_m"]>=.004

def test_two_pin_stations_angle_and_equal_radius_replay():
    import math
    from projects.manipulator.stock_interference import _pin_station_tolerances
    cone={"maximum_half_angle_rad":.003520719380128426,"status":"limited"}
    def study(a,b):
        return _pin_station_tolerances(cone,.1,a,b)
    design=study(.00015,.00020)
    # Opposite radial errors in one transverse direction attain the largest tilt.
    assert design["worst_case_half_angle_upper_rad"]==pytest.approx(math.atan2(.00035,.1))
    assert design["passes"] and not study(.00015,.00021)["passes"]
    radius=design["maximum_equal_radius_m"]
    assert radius==pytest.approx(.05*math.tan(cone["maximum_half_angle_rad"]))
    assert design["equal_diametric_zone_m"]==2*radius and study(radius,radius)["passes"]
    over=math.nextafter(radius,math.inf)
    assert not study(over,over)["passes"]
    assert study(0.,0.)["worst_case_half_angle_upper_rad"]==0.
    unknown=_pin_station_tolerances({"status":"unassessed","maximum_half_angle_rad":None},.1,0.,0.)
    assert unknown["passes"] is None and unknown["status"]=="unassessed"

def test_pin_station_minimum_span_replays_adjacent_floating_bounds():
    import math
    import sys
    from projects.manipulator.stock_interference import _pin_station_tolerances
    def study(span=.1,a=.00015,b=.00021,angle=.003520719380128426):
        cone={"maximum_half_angle_rad":angle,"status":"unassessed" if angle is None else "limited"}
        return _pin_station_tolerances(cone,span,a,b)
    design=study()
    minimum=design["minimum_axial_span_m"]
    assert minimum==pytest.approx(.00036/math.tan(design["allowable_half_angle_rad"]),rel=2e-15)
    assert design["span_margin_m"]==.1-minimum<0 and design["span_sizing_status"]=="finite_minimum"
    assert study(minimum)["passes"] and not study(math.nextafter(minimum,0.))["passes"]
    assert study(minimum)["worst_case_half_angle_upper_rad"]==design["minimum_span_replay_upper_rad"]
    assert study(b=.00020)["span_margin_m"]>0
    for free in (study(a=0.,b=0.,angle=0.),study(angle=math.pi/2)):
        assert free["span_sizing_status"]=="any_positive_span" and free["minimum_axial_span_m"] is None
        assert free["span_infimum_m"]==0. and free["span_margin_m"]==.1
    assert study(angle=0.)["span_sizing_status"]=="no_finite_span"
    assert study(a=sys.float_info.max,b=sys.float_info.max)["span_sizing_status"]=="no_representable_span"
    assert study(angle=None)["span_sizing_status"]=="unassessed"

def test_manufactured_station_spacing_rounds_bounds_and_replays_minimum_nominal():
    import math
    from fractions import Fraction
    from projects.manipulator.stock_interference import _manufacturing_span, _pin_station_tolerances
    cone=dict(maximum_half_angle_rad=.003520719380128426,status="limited")
    def study(nominal,tolerance,r1=.00015,r2=.00021,c=cone):
        check=_pin_station_tolerances(c,nominal,r1,r2)
        return check,_manufacturing_span(c,nominal,r1,r2,tolerance,check)
    nominal,t=.102252,.00001
    check,result=study(nominal,t)
    assert check["passes"] and not result["passes"]
    assert Fraction(result["minimum_manufactured_span_m"])<=Fraction(nominal)-Fraction(t)
    minimum=result["minimum_nominal_span_m"]
    assert Fraction(minimum)>=Fraction(check["minimum_axial_span_m"])+Fraction(t)
    assert study(minimum,t)[1]["passes"]
    assert not study(math.nextafter(minimum,0.),t)[1]["passes"]
    assert result["nominal_span_margin_m"]==nominal-minimum
    assert study(nominal,0.)[1]["minimum_nominal_span_m"]==check["minimum_axial_span_m"]
    assert study(.01,.01)[1]["status"]=="nonpositive_minimum_spacing"
    free=study(.01,.001,0.,0.)[1]
    assert free["passes"] and free["minimum_nominal_span_m"] is None and free["nominal_span_infimum_m"]==.001
    unknown=study(.01,.001,c=dict(maximum_half_angle_rad=None,status="unassessed"))[1]
    assert unknown["passes"] is None and unknown["nominal_sizing_status"]=="unassessed"

def test_pin_station_qualification_requires_all_declared_checks_at_requested_basis():
    from projects.manipulator.startup_torque import _pin_station_qualification
    records={"tool":{"pin_stations":{"passes":True,"status":"supported"}},
             "part":{"pin_stations":{"passes":True,"status":"supported","manufacturing_span":{"passes":False,"status":"exceeds_supported_cone"}}}}
    def qualify(tolerances):
        return _pin_station_qualification(["tool","part"],tolerances,{"grasp_axis_cone_sizing":records})
    assert qualify({})["passes"]
    result=qualify({"part":.001})
    assert not result["passes"] and result["attachments"]["part"]["basis"]=="manufacturing_span"
    assert result["attachments"]["tool"]["basis"]=="fixed_span"
    del records["part"]["pin_stations"]["manufacturing_span"]
    assert qualify({"part":0.})["attachments"]["part"]["status"]=="unassessed"
    del records["tool"]
    assert not qualify({})["passes"]

def test_individual_station_radius_limits_replay_with_other_side_fixed():
    import math
    from projects.manipulator.stock_interference import _pin_station_tolerances, _manufacturing_span
    cone={"maximum_half_angle_rad":.003520719380128426,"status":"limited"}
    def study(a,b,span=.1,c=cone):
        return _pin_station_tolerances(c,span,a,b)
    a,b=.00015,.00021
    actual=study(a,b)
    for side,fixed in (("a",b),("b",a)):
        row=actual["individual_radius_sizing"][side]
        cap=row["maximum_radius_m"]
        assert row["fixed_opposite_radius_m"]==fixed and row["radius_margin_m"]<0
        assert cap==pytest.approx(.1*math.tan(cone["maximum_half_angle_rad"])-fixed)
        def replay(r):
            return study(r,b) if side=="a" else study(a,r)
        assert replay(cap)["passes"] and not replay(math.nextafter(cap,math.inf))["passes"]
        assert replay(cap)["worst_case_half_angle_upper_rad"]==row["replay_upper_rad"]
    wall=_manufacturing_span(cone,.1,a,b,.00001,actual)
    short=study(a,b,wall["minimum_manufactured_span_m"])
    assert wall["individual_radius_sizing"]==short["individual_radius_sizing"]
    assert short["individual_radius_sizing"]["b"]["maximum_radius_m"]<actual["individual_radius_sizing"]["b"]["maximum_radius_m"]
    blocked=study(.0004,0.)["individual_radius_sizing"]
    assert blocked["b"]["status"]=="fixed_radius_exceeds_cone" and blocked["b"]["maximum_radius_m"] is None
    assert blocked["a"]["maximum_radius_m"]>0.
    assert study(0.,0.,c=dict(maximum_half_angle_rad=0.,status="limited"))["individual_radius_sizing"]["a"]["maximum_radius_m"]==0.
    assert study(a,b,c=dict(maximum_half_angle_rad=math.pi/2,status="all_axis_lines"))["individual_radius_sizing"]["b"]["status"]=="unbounded"
    assert study(a,b,c=dict(maximum_half_angle_rad=None,status="unassessed"))["individual_radius_sizing"]["a"]["status"]=="unassessed"

def test_station_proportional_radius_scale_preserves_asymmetry_and_replays():
    import math
    from projects.manipulator.stock_interference import _pin_station_tolerances
    def study(a,b,limit):
        return _pin_station_tolerances(dict(maximum_half_angle_rad=limit,status="unassessed" if limit is None else "limited"),
                                       .1,a,b)
    limit=.003520719380128426
    for a,b in [(.00015,.00021),(0.,.0004),(.0004,0.)]:
        sized=study(a,b,limit)["proportional_radius_sizing"]
        scale=sized["maximum_scale"]
        assert scale==pytest.approx(.1*math.tan(limit)/(a+b))
        assert (scale*a,scale*b)==(sized["supported_radius_a_m"],sized["supported_radius_b_m"])
        replay=study(a*scale,b*scale,limit)
        assert replay["passes"] and replay["worst_case_half_angle_upper_rad"]==sized["replay_upper_rad"]
        over=math.nextafter(scale,math.inf)
        assert not study(a*over,b*over,limit)["passes"]
    assert study(0.,0.,0.)["proportional_radius_sizing"]["maximum_scale"]==1.
    assert study(.0001,.0002,0.)["proportional_radius_sizing"]["maximum_scale"]==0.
    assert study(.0001,.0002,None)["proportional_radius_sizing"]["maximum_scale"] is None

def test_station_drawing_strategy_selects_explicit_short_end_reserved_evidence():
    from projects.manipulator.startup_torque import _pin_station_qualification
    a,b=.00015,.00021
    def drawing(ra,rb):
        return dict(status="supported",usable=True,clearance_passes=True,radius_a_m=ra,radius_b_m=rb,
                    worst_case_half_angle_upper_rad=.002,clearance_headroom_m=.000001)
    both=drawing(.000149,.000209)
    both["one_sided"]={"a":drawing(.000149,b),"b":drawing(a,.000209)}
    raw=dict(passes=False,status="exceeds_supported_cone")
    reserved=dict(raw,manufacturing_span=dict(raw,drawing_radii=both))
    station=dict(raw,clearance_reserve=reserved)
    records=dict(grasp_axis_cone_sizing={"p":{"pin_stations":station},"q":{"pin_stations":{"passes":True,"status":"supported"}}})
    def check(mode):
        return _pin_station_qualification({"p":(.1,a,b),"q":(.12,a,b)},{"p":.00001},records,{"p":.000001},{"p":mode})
    for mode,pair in [("a-only",[.000149,b]),("b-only",[a,.000209]),("both",[.000149,.000209])]:
        result=check(mode)
        assert result["passes"] and result["attachments"]["p"]["applied_radii_m"]==pair
        assert result["attachments"]["p"]["input_station_passes"] is False
        assert "strategy" not in result["attachments"]["q"]
    both["one_sided"]["a"].update(status="rounded_to_zero",usable=False)
    assert not check("a-only")["passes"] and check("a-only")["attachments"]["p"]["applied_radii_m"] is None
    del both["one_sided"]["b"]
    assert not check("b-only")["passes"]
    del both["radius_b_m"]
    assert not check("both")["passes"]

def test_export_startup_layout_csv_matches_selection_and_never_overwrites(tmp_path):
    import csv
    from projects.manipulator.selection_csv import write_layout_selection_csv
    stock=dict(outer_height_m=.086,outer_width_m=.048,nominal_wall_m=.0045,nominal_forearm_mass_kg=.509)
    drawings={"part":dict(strategy="a-only",radii_m=[.000149,.000210]),"probe":dict(strategy="both",radii_m=[.0001,.0002])}
    geometry={"pin_station_qualification":{"attachments":{name:dict(basis="manufacturing_span",clearance_headroom_m=4e-7)
                                                         for name in drawings}}}
    candidate=dict(stock,passes=True,geometry=geometry,rejection_reasons=[],
                   governing_startup_forearm_root_stress=dict(peak_pa=5e6,pose="reach",wall_m=.0043),
                   governing_startup_tcp_bending=dict(peak_m=.000365,pose="other",wall_m=.0047))
    loser=dict(candidate,nominal_wall_m=.003,passes=False,rejection_reasons=[{"check":"stress"}])
    group=dict(layout="offset,grip",length_change_m=.004,status="selected",missing_requirements=[],
               selected=dict(stock,applied_pin_drawings=drawings),candidates=[loser,candidate])
    no_match=dict(group,selected=None,candidates=[loser],status="no_match")
    incomplete=dict(no_match,status="incomplete_requirements",missing_requirements=["startup_torque"])
    path=tmp_path/"study.csv"
    write_layout_selection_csv(dict(comparisons=[no_match,incomplete,group]),path)
    with path.open(newline="") as source:
        failed,missing,part,probe=csv.DictReader(source)
    assert failed["status"]=="no_match" and failed["unmet_checks"]=="stress" and failed["outer_height_m"]==""
    assert "startup_torque" in missing["unmet_checks"]
    assert part["layout"]=="offset,grip" and float(part["nominal_wall_m"])==.0045
    assert float(part["startup_forearm_root_stress_pa"])==5e6 and part["stress_pose"]=="reach"
    assert float(part["startup_tcp_bending_m"])==.000365 and part["bending_pose"]=="other"
    assert float(part["applied_radius_a_m"])==.000149 and probe["drawing_strategy"]=="both"
    assert float(probe["station_clearance_headroom_m"])==4e-7
    original=path.read_bytes()
    with pytest.raises(FileExistsError):
        write_layout_selection_csv(dict(comparisons=[]),path)
    assert path.read_bytes()==original
    with pytest.raises(ValueError,match="no matching passing candidate"):
        write_layout_selection_csv(dict(comparisons=[group,dict(group,candidates=[loser])]),tmp_path/"broken.csv")
    assert list(tmp_path.iterdir())==[path]
    plain=tmp_path/"plain.csv"
    write_layout_selection_csv(dict(comparisons=[dict(group,selected=stock,candidates=[dict(candidate,geometry={})])]),plain)
    assert len(plain.read_text().splitlines())==2 and b"\r" not in plain.read_bytes()
    unsafe=tmp_path/"escaped.csv"
    write_layout_selection_csv(dict(comparisons=[dict(no_match,layout=" =1+1",length_change_m=-.004)]),unsafe)
    with unsafe.open(newline="") as source:
        escaped=next(csv.DictReader(source))
    assert escaped["layout"]=="' =1+1" and escaped["length_change_m"]=="-0.004"

def test_all_candidate_csv_records_signed_checks_and_candidate_status(tmp_path):
    import csv
    import json
    from projects.manipulator.selection_csv import write_layout_candidates_csv
    def stock(wall,passes):
        return dict(outer_height_m=.086,outer_width_m=.048,nominal_wall_m=wall,nominal_forearm_mass_kg=wall*120,
                    passes=passes,rejection_reasons=[],geometry={})
    selected=stock(.0045,True)
    eligible=stock(.005,True)
    rejected=stock(.003,False)
    unassessed=stock(.002,None)
    rejected.update(governing_startup_forearm_root_stress=dict(peak_pa=8e6,limit_pa=7e6,headroom_pa=-1e6),
                    governing_startup_tcp_bending=dict(peak_m=.00038,limit_m=.00037,headroom_m=-.00001),
                    governing_startup_joint=dict(joint="shoulder",rating_nm=195.5,required_rating_nm=196,headroom_nm=-.5),
                    rejection_reasons=[dict(check="startup_tcp_bending",pose="extended")])
    rejected["geometry"]={"pin_station_qualification":{"attachments":{"workpiece":dict(basis="manufacturing_span",
                          clearance_headroom_m=-.000001,status="exceeds_supported_cone")}}}
    group=dict(layout=" =1+1",length_change_m=.004,status="selected",missing_requirements=[],selected=selected,
               candidates=[rejected,eligible,selected,unassessed])
    path=tmp_path/"candidates.csv"
    write_layout_candidates_csv(dict(comparisons=[group]),path)
    with path.open(newline="") as f:
        bad,other,winner,unknown=csv.DictReader(f)
    assert [x["candidate_status"] for x in (bad,other,winner,unknown)]==["rejected","eligible","selected","unassessed"]
    assert bad["layout"]=="' =1+1" and bad["status"]=="selected" and bad["station_status"]=="exceeds_supported_cone"
    assert [float(bad[k]) for k in ("stress_headroom_pa","bending_headroom_m","joint_rating_headroom_nm","station_clearance_headroom_m")]==[-1e6,-.00001,-.5,-.000001]
    assert json.loads(bad["rejection_details"])==rejected["rejection_reasons"] and bad["unmet_checks"]=="startup_tcp_bending"
    assert unknown["stress_headroom_pa"]=="" and b"\r" not in path.read_bytes()
    original=path.read_bytes()
    with pytest.raises(FileExistsError):
        write_layout_candidates_csv(dict(comparisons=[]),path)
    assert original==path.read_bytes()

def test_layout_stock_pareto_strict_dominance_ties_and_csv(tmp_path):
    import csv
    from projects.manipulator.selection_csv import write_layout_candidates_csv
    from projects.manipulator.startup_torque import _compare_pareto_stock
    def stock(wall,mass,stress,bending,passes=True):
        return dict(outer_height_m=.086,outer_width_m=.048,nominal_wall_m=wall,nominal_forearm_mass_kg=mass,passes=passes,
                    governing_startup_forearm_root_stress=dict(peak_pa=stress),governing_startup_tcp_bending=dict(peak_m=bending),
                    geometry={},rejection_reasons=[])
    rows=[stock(.001,1,5,3),stock(.002,1,5,3),stock(.003,2,5,3),stock(.004,2,4,4),
          stock(.005,.1,.1,.1,False),stock(.006,.2,None,.01),stock(.007,.1,-.01,.1),stock(.008,.1,.1,float("nan")),
          stock(.009,.1,.1,.1,None)]
    group=dict(candidates=rows,layout="grip",length_change_m=.004,status="selected",missing_requirements=[],
               selected={k:rows[0][k] for k in ("outer_height_m","outer_width_m","nominal_wall_m","nominal_forearm_mass_kg")})
    plain=tmp_path/"plain.csv"
    write_layout_candidates_csv(dict(comparisons=[group]),plain)
    assert "pareto_status" not in plain.read_text().splitlines()[0]
    _compare_pareto_stock(group)
    assert group["pareto_comparison"]["compared"]==4 and group["pareto_comparison"]["nondominated"]==3
    assert [r["pareto"]["status"] for r in rows]==["nondominated","nondominated","dominated","nondominated",
                "rejected","unassessed_metrics","unassessed_metrics","unassessed_metrics","unassessed"]
    assert rows[2]["pareto"]["dominated_by"]["nominal_wall_m"]==.001
    path=tmp_path/"pareto.csv"
    write_layout_candidates_csv(dict(comparisons=[group]),path)
    with path.open(newline="") as source:
        exported=list(csv.DictReader(source))
    assert exported[0]["candidate_status"]=="selected" and exported[0]["pareto_status"]=="nondominated"
    assert exported[2]["dominated_by_nominal_wall_m"]=="0.001"
    assert exported[5]["pareto_unassessed_metrics"]=="startup_forearm_root_stress_pa"

def test_envelope_csv_and_pareto_keep_oversize_rejection_evidence(tmp_path):
    import csv
    import math
    from projects.manipulator.startup_torque import _apply_stock_envelope, _compare_pareto_stock
    from projects.manipulator.selection_csv import write_layout_candidates_csv
    def stock(height,width):
        return dict(outer_height_m=height,outer_width_m=width,nominal_wall_m=.004,nominal_forearm_mass_kg=.5,
                    governing_startup_forearm_root_stress=dict(peak_pa=1.),governing_startup_tcp_bending=dict(peak_m=.001),
                    passes=True,rejection_reasons=[],geometry={})
    exact=stock(.082,.043)
    width=stock(.043,.082)
    both=stock(math.nextafter(.082,math.inf),math.nextafter(.043,math.inf))
    both["rejection_reasons"]=[dict(check="stress")]
    group=dict(status="selected",layout="grip",length_change_m=.004,missing_requirements=[],
               candidates=[exact,width,both],selected=exact)
    _apply_stock_envelope(group,.082,.043)
    _compare_pareto_stock(group)
    assert group["pareto_comparison"]["compared"]==1
    assert [r["check"] for r in both["rejection_reasons"]]==["stress","stock_outer_height","stock_outer_width"]
    assert [r["check"] for r in width["rejection_reasons"]]==["stock_outer_width"]
    path=tmp_path/"envelope.csv"
    write_layout_candidates_csv(dict(comparisons=[group]),path)
    with path.open(newline="") as source:
        a,b,c=csv.DictReader(source)
    assert a["outer_width_headroom_m"]=="0.0" and float(b["outer_width_headroom_m"])<0
    assert c["pareto_status"]=="rejected" and a["max_outer_height_m"]=="0.082"

def test_manufactured_envelope_checks_total_gap_at_decimal_drawing_boundary(tmp_path):
    import csv
    import math
    from projects.manipulator.startup_torque import _apply_stock_envelope
    from projects.manipulator.selection_csv import write_layout_candidates_csv
    def apply(width,oversize,reserve):
        row=dict(outer_height_m=.076,outer_width_m=.043,nominal_wall_m=.0072,nominal_forearm_mass_kg=.68,
                 passes=True,rejection_reasons=[],geometry={})
        group=dict(candidates=[row],selected=None,layout="grip",length_change_m=.004,status="no_match",missing_requirements=[])
        _apply_stock_envelope(group,.082,width,oversize,reserve)
        return group,row
    g,r=apply(.0435,(.0002,.0002),(.0003,.0003))
    fit=r["stock_envelope"]
    assert r["passes"] and fit["worst_width_fit_headroom_m"]==0. and fit["worst_outer_width_m"]==.0432
    assert fit["worst_height_fit_headroom_m"]==.0055
    g,r=apply(math.nextafter(.0435,0.),(.0002,.0002),(.0003,.0003))
    assert not r["passes"] and r["rejection_reasons"][0]["headroom_m"]<0.
    assert r["stock_envelope"]["outer_width_headroom_m"]>0.
    assert apply(.0432,(0.,.0002),None)[1]["passes"]
    assert apply(.0433,None,(0.,.0003))[1]["passes"]
    path=tmp_path/"fit.csv"
    write_layout_candidates_csv(dict(comparisons=[g]),path)
    with path.open(newline="") as f:
        line=next(csv.DictReader(f))
    assert line["width_oversize_m"]=="0.0002" and line["width_clearance_reserve_m"]=="0.0003"
    assert float(line["worst_width_fit_headroom_m"])<0. and line["candidate_status"]=="rejected"


def test_two_load_joint_sizing_keeps_independent_axes_and_rounds_installed_rating_up():
    from fractions import Fraction
    import math
    from projects.manipulator.startup_torque import _combined_startup_ratings

    def stock(demands):
        records = {j:dict(joint=j,rating_nm=1.,required_rating_nm=d,pose="extended",stock="minimum",wall_m=.003)
                   for j,d in zip(("a","b"),demands)}
        return dict(outer_height_m=.08,outer_width_m=.04,startup_rating_witnesses_by_joint=records)

    nominal,high=stock([.1,.125]),stock([.05,.8])
    nominal["undersize_corners"]={"width_only":stock([.2,.04])}
    high["undersize_corners"]={"width_only":stock([.15,.1])}
    load_cases=[("nominal",{"payload_kg":1.},nominal),("high",{"payload_kg":1.1},high)]
    result=_combined_startup_ratings(load_cases,["a","b"],.2)
    a,b=result["joints"].values()
    assert result["status"]=="assessed"
    assert (a["witness"]["payload_case"],a["witness"]["dimension_case"])==("nominal","width_only")
    assert (b["witness"]["payload_case"],b["witness"]["dimension_case"])==("high","nominal")
    exact=Fraction(.8)+Fraction(.2)
    assert Fraction(math.nextafter(b["required_installed_rating_nm"],0.))<exact<=Fraction(b["required_installed_rating_nm"])
    assert b["upgrade_nm"]>0 and a["upgrade_nm"]==0
    high["undersize_corners"]["width_only"]["startup_rating_witnesses_by_joint"]={}
    missing=_combined_startup_ratings(load_cases,["a","b"],.2)
    assert missing["status"]=="unassessed" and not missing["joints"]
    assert missing["unassessed_cases"]==[dict(payload_case="high",dimension_case="width_only")]
