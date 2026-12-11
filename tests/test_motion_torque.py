"""Checks for the timed loaded six-axis torque comparison."""
import json
import subprocess
import sys

import numpy as np
import pytest

from core.assembly import position_jacobian
from projects.manipulator.arm import build_arm, starting_sections
from projects.manipulator.motion_torque import _point_acceleration, motion_screen


START = [0, -.4, 0, 0, 0, 0]
END = [0, .4, 0, 0, 0, 0]
RATINGS = [10, 32, 21, 5, 8, 5]


def test_world_tip_acceleration_matches_circular_motion():
    arm = build_arm(starting_sections())
    q = np.zeros(6)
    qd, qdd = q.copy(), q.copy()
    qd[1], qdd[1] = 2., 3.
    jac = position_jacobian(arm, q)
    # Changing only the shoulder traces a circle of radius 0.6 m.
    expected = 3. * jac[:, 1] + [-.6 * 2.**2, 0., 0.]
    assert _point_acceleration(arm, q, qd, qdd, jac) == pytest.approx(expected, abs=1e-9)


def test_loaded_motion_peaks_vary_with_time_and_match_static_when_held():
    fast = motion_screen(START, END, .7, RATINGS)
    slow = motion_screen(START, END, 1.4, RATINGS)
    assert fast["static_passes"] and slow["static_passes"]
    assert not fast["moving_passes"] and slow["moving_passes"]
    assert fast["joints"]["j2_shoulder"]["moving_required_nm"] == pytest.approx(40.708575)
    assert fast["joints"]["j2_shoulder"]["moving_peak_time_s"] == pytest.approx(.14)
    for key, row in fast["joints"].items():
        assert row["static_required_nm"] == slow["joints"][key]["static_required_nm"]
    held = motion_screen(START, START, .7, RATINGS, samples=5)
    for row in held["joints"].values():
        assert row["moving_required_nm"] == pytest.approx(row["static_required_nm"])
        assert row["moving_rms_nm"] * held["margin"] == pytest.approx(row["static_required_nm"])


def test_dynamic_payload_adds_point_mass_inertia_on_horizontal_yaw_move():
    # Pure base yaw has zero gravity torque. A payload at radius .6 m
    # requires m*r²*alpha additional yaw torque at the acceleration peak.
    start, end = [0.]*6, [.5, 0., 0., 0., 0., 0.]
    rows = [motion_screen(start, end, 1., RATINGS, payload_kg=m, samples=5,
                          margin=1.)["joints"]["j1_base_yaw"] for m in (0., 3.)]
    assert rows[1]["moving_required_nm"] - rows[0]["moving_required_nm"] == pytest.approx(
        3. * .6**2 * (.5 * 60 * .25 * .75 * .5))


@pytest.mark.parametrize("kwargs", [dict(samples=130), dict(samples=4), dict(duration_s=0),
                                    dict(payload_kg=-1), dict(start_rad=[0]*5),
                                    dict(end_rad=[99]*6), dict(limits_nm=[float("nan")]*6)])
def test_bad_motion_arguments(kwargs):
    args = dict(start_rad=START, end_rad=END, duration_s=.7, limits_nm=RATINGS)
    with pytest.raises(ValueError):
        motion_screen(**(args | kwargs))


def test_motion_cli_emits_json():
    result = subprocess.check_output([sys.executable, "-m", "projects.manipulator.motion_torque",
                                      "--start-rad", *map(str, START), "--end-rad", *map(str, END),
                                      "--limits-nm", *map(str, RATINGS), "--duration-s", ".7",
                                      "--samples", "5"])
    assert len(json.loads(result)["joints"]) == 6


def test_signed_cancellation_yields_two_duration_bounds():
    from projects.manipulator.motion_torque import _duration_interval
    # |3 - 4/T²| <= 1 gives 1 <= T <= sqrt(2).
    g = np.array([[0.], [3.], [0.]])
    h = np.array([[0.], [-4.], [0.]])
    result = _duration_interval(g, h, [1.], ["shoulder"])
    assert result["min_duration_s"] == pytest.approx(1.)
    assert result["max_duration_s"] == pytest.approx(np.sqrt(2))
    assert result["min_at"] == result["max_at"] == {"joint": "shoulder", "path_fraction": .5}
    h[1] = 4.
    assert not _duration_interval(g, h, [1.], ["shoulder"])["feasible"]
    h[1] = 0.
    assert not _duration_interval(g, h, [1.], ["shoulder"])["feasible"]
    g[1] = 0.
    free = _duration_interval(g, h, [1.], ["shoulder"])
    assert free["min_duration_s"] == 0. and free["max_duration_s"] is None


def test_limiting_move_duration_replays_in_full_motion_screen():
    low = motion_screen(START, END, .7, RATINGS)["duration_interval"]
    assert low["min_at"] == {"joint": "j2_shoulder", "path_fraction": .25}
    assert low["min_duration_s"] == pytest.approx(1.10551203483)
    assert low["max_duration_s"] is None
    for delta in (-.0001, .0001):
        report = motion_screen(START, END, low["min_duration_s"] + delta, RATINGS)
        assert report["moving_passes"] == (delta > 0)
        assert report["duration_interval"] == low


def test_exact_speed_governs_between_even_grid_samples():
    speeds = [2., 1., 2., 2., 2., 2.]
    for duration, passed in ((1.4, False), (1.5, True)):
        result = motion_screen(END, START, duration, RATINGS, samples=20, speed_limits_rad_s=speeds)
        assert result["moving_passes"]
        assert result["speed_passes"] is passed and result["combined_passes"] is passed
        assert result["joints"]["j2_shoulder"]["peak_speed_rad_s"] == pytest.approx(1.5/duration)
        assert result["joints"]["j1_base_yaw"]["peak_speed_rad_s"] == 0
        interval = result["combined_duration_interval"]
        assert interval["min_duration_s"] == 1.5 and interval["max_duration_s"] is None
        assert interval["min_constraint"] == "speed" and interval["min_at"]["path_fraction"] == .5


def test_speed_floor_intersects_finite_torque_ceiling_inclusively():
    from projects.manipulator.motion_torque import _apply_duration_floor
    torque = dict(feasible=True, min_duration_s=1., max_duration_s=2.,
                  min_at={"joint": "a"}, max_at={"joint": "b"})
    assert _apply_duration_floor(torque, .5, "c")["min_constraint"] == "torque"
    point = _apply_duration_floor(torque, 2., "c")
    assert point["feasible"] and point["min_duration_s"] == point["max_duration_s"] == 2.
    assert not _apply_duration_floor(torque, 2.1, "c")["feasible"]


@pytest.mark.parametrize("speeds", [[1.]*5, [0.]*6, [float("nan")]*6, [float("inf")]*6])
def test_invalid_output_speed_ratings(speeds):
    with pytest.raises(ValueError, match="speed"):
        motion_screen(START, END, 1., RATINGS, speed_limits_rad_s=speeds)


def test_round_trip_rms_integrates_squared_torque_and_weights_distinct_dwells():
    from projects.manipulator.motion_torque import _cycle_rms
    # Each 2 s leg has sampled torque 1, 3, 2 N·m. Trapezoidal integral
    # of its square is (1+9)/2 + (9+4)/2 = 11.5 N²·m²·s.
    move = np.array([[1.], [3.], [2.]])
    result, period = _cycle_rms(np.array([0., .5, 1.]), move, move[::-1], move[0], move[-1], 2., 2., [3., 5.])
    assert period == 12.
    assert result[0] == pytest.approx(np.sqrt((2*11.5 + 3*1 + 5*4)/12))


def test_loaded_cycle_limits_include_peak_speed_and_continuous_requirements():
    args = dict(speed_limits_rad_s=[2, 1, 2, 2, 2, 2], endpoint_dwells_s=(.5, 1.))
    for t, rating, ok_rms, ok_cycle in ((1.5, 26., False, False), (1.5, 27., True, True),
                                         (1.4, 27., True, False)):
        r = motion_screen(START, END, t, RATINGS,
                          continuous_limits_nm=[8, rating, 18, 4, 7, 4], **args)
        assert r["cycle"]["continuous_passes"] is ok_rms
        assert r["cycle"]["passes"] is ok_cycle
        assert r["cycle"]["period_s"] == 2*t + 1.5
        if t == 1.5:
            shoulder = r["joints"]["j2_shoulder"]
            assert shoulder["cycle_rms_nm"] == pytest.approx(20.068615)
            assert shoulder["cycle_required_nm"] == pytest.approx(26.089199)


def test_time_reversed_round_trip_rms_matches_explicit_return():
    reverse = motion_screen(END, START, 1.5, RATINGS)
    forward = motion_screen(START, END, 1.5, RATINGS, continuous_limits_nm=RATINGS)
    for name, row in forward["joints"].items():
        two_leg_rms = np.hypot(row["moving_rms_nm"], reverse["joints"][name]["moving_rms_nm"])/np.sqrt(2.)
        assert row["cycle_rms_nm"] == pytest.approx(two_leg_rms)


@pytest.mark.parametrize("args", [dict(continuous_limits_nm=[0.]*6),
                                  dict(continuous_limits_nm=[1.]*5),
                                  dict(endpoint_dwells_s=(0., 1.)),
                                  dict(endpoint_dwells_s=(-1., 0.)),
                                  dict(endpoint_dwells_s=(0., float("inf")))])
def test_invalid_continuous_ratings_and_dwells(args):
    with pytest.raises(ValueError):
        motion_screen(START, END, 1., RATINGS, **args)


@pytest.mark.parametrize("outbound_kg,return_kg,ok", [(3., 0., True), (0., 4., False)])
def test_different_return_mass_replays_leg_and_holds_next_departure_load(outbound_kg, return_kg, ok):
    t, ds, de = 1.5, .5, 1.
    r = motion_screen(START, END, t, RATINGS, payload_kg=outbound_kg, return_payload_kg=return_kg,
                      endpoint_dwells_s=(ds, de), continuous_limits_nm=[8, 26, 18, 4, 7, 4])
    reverse = motion_screen(END, START, t, RATINGS, payload_kg=return_kg)
    assert r["cycle"]["outbound_peak_passes"] and r["cycle"]["continuous_passes"]
    assert r["cycle"]["return_peak_passes"] == reverse["moving_passes"] == ok
    assert r["cycle"]["passes"] == ok
    start = motion_screen(START, START, t, RATINGS, payload_kg=outbound_kg, samples=5)
    end = motion_screen(END, END, t, RATINGS, payload_kg=return_kg, samples=5)
    for name, row in r["joints"].items():
        back = reverse["joints"][name]
        assert row["return_peak_required_nm"] == pytest.approx(back["moving_required_nm"])
        a, b = start["joints"][name]["moving_rms_nm"], end["joints"][name]["moving_rms_nm"]
        assert abs(row["start_dwell_holding_nm"]) == pytest.approx(a)
        assert abs(row["end_dwell_holding_nm"]) == pytest.approx(b)
        energy = t*(row["moving_rms_nm"]**2 + back["moving_rms_nm"]**2) + ds*a**2 + de*b**2
        assert row["cycle_rms_nm"] == pytest.approx(np.sqrt(energy/(2*t + ds + de)))


@pytest.mark.parametrize("mass", [-1., float("nan"), float("inf")])
def test_invalid_return_mass(mass):
    with pytest.raises(ValueError, match="return payload"):
        motion_screen(START, END, 1., RATINGS, return_payload_kg=mass)


@pytest.mark.parametrize("return_s,ok", [(1., False), (2., True)])
def test_unequal_leg_cycle_matches_separate_reverse_motion_and_integral(return_s, ok):
    outbound_s, ds, de = 1.5, .5, 1.
    speeds = [2, 1, 2, 2, 2, 2]
    report = motion_screen(START, END, outbound_s, RATINGS, return_duration_s=return_s,
                           return_payload_kg=0., continuous_limits_nm=RATINGS,
                           speed_limits_rad_s=speeds, endpoint_dwells_s=(ds, de))
    reverse = motion_screen(END, START, return_s, RATINGS, payload_kg=0., speed_limits_rad_s=speeds)
    cycle = report["cycle"]
    assert cycle["period_s"] == outbound_s + return_s + ds + de
    assert cycle["outbound_speed_passes"] and cycle["outbound_peak_passes"]
    assert cycle["return_peak_passes"] and cycle["continuous_passes"]
    assert cycle["return_speed_passes"] is ok and cycle["passes"] is ok
    for name, row in report["joints"].items():
        back = reverse["joints"][name]
        assert row["return_peak_required_nm"] == pytest.approx(back["moving_required_nm"])
        assert row["return_peak_speed_rad_s"] == pytest.approx(back["peak_speed_rad_s"])
        if row["return_peak_required_nm"]:
            assert row["return_peak_time_s"] == pytest.approx(back["moving_peak_time_s"])
        energy = (outbound_s * row["moving_rms_nm"]**2 + return_s * back["moving_rms_nm"]**2
                  + ds * row["start_dwell_holding_nm"]**2 + de * row["end_dwell_holding_nm"]**2)
        assert row["cycle_rms_nm"] == pytest.approx(np.sqrt(energy / cycle["period_s"]))


@pytest.mark.parametrize("duration", [0., -1., float("nan"), float("inf")])
def test_invalid_return_duration(duration):
    with pytest.raises(ValueError, match="return duration"):
        motion_screen(START, END, 1., RATINGS, return_duration_s=duration)


def test_motion_section_change_matches_parallel_axis_yaw_inertia():
    from projects.manipulator.arm import Section
    from projects.manipulator.spec import SPEC
    delta_q = .5
    result = motion_screen([0.]*6, [delta_q, 0., 0., 0., 0., 0.], 1., RATINGS,
                           samples=5, margin=1., section_overrides={"forearm": Section(.07, .05, .003)})
    # Shell removed when the cavity grows from 62x42 to 64x44 mm. The yaw
    # axis passes through the shoulder, perpendicular to the forearm's length.
    length = SPEC.forearm_m
    r = SPEC.upper_arm_m + length / 2
    def cavity_inertia(height, width):
        mass = height * width * length * 2670.
        return mass * (r*r + (length*length + width*width)/12)
    inertia_delta = cavity_inertia(.062, .042) - cavity_inertia(.064, .044)
    sampled_peak_acc = delta_q * 60 * .25 * .75 * .5
    assert result["delta_by_joint"]["j1_base_yaw"]["moving_required_nm"] == pytest.approx(
        inertia_delta * sampled_peak_acc)
    assert result["delta_by_joint"]["j1_base_yaw"]["static_required_nm"] == 0.


def test_cli_section_comparison_and_default_compatibility():
    cmd = [sys.executable, "-m", "projects.manipulator.motion_torque",
           "--start-rad", *map(str, START), "--end-rad", *map(str, END),
           "--limits-nm", "10", "40.5", "26.1", "5", "10", "5", "--duration-s", ".7",
           "--return-duration-s", "1.4", "--return-payload-kg", "0"]
    default = json.loads(subprocess.check_output(cmd))
    comparison = json.loads(subprocess.check_output(cmd + ["--compare-section", "forearm", ".07", ".05", ".003"]))
    baseline, candidate = comparison["baseline"], comparison["candidate"]
    assert all(baseline[key] == value for key, value in default.items())
    assert not baseline["cycle"]["passes"] and candidate["cycle"]["passes"]
    assert candidate["joints"]["j2_shoulder"]["moving_required_nm"] == pytest.approx(40.30931)
    assert comparison["delta_link_mass_kg"] == pytest.approx(-.09365784923)
    assert comparison["delta_by_joint"]["j2_shoulder"]["cycle_rms_nm"] < 0


def test_motion_rejects_unknown_section_override():
    from projects.manipulator.arm import Section
    with pytest.raises(ValueError, match="Unknown link"):
        motion_screen(START, END, 1., RATINGS, section_overrides={"unknown": Section(.07,.05,.003)})


def test_refined_peak_catches_between_sample_elbow_overload():
    from projects.manipulator.arm import Section
    params = dict(return_duration_s=1.4, return_payload_kg=0.,
                  section_overrides={"forearm": Section(.07, .05, .003)})
    limits = [10., 40.5, 26.1, 5., 10., 5.]
    coarse = motion_screen(START, END, .7, limits, **params)["candidate"]
    fine = motion_screen(START, END, .7, limits, refine_peaks=True, **params)["candidate"]
    assert coarse["cycle"]["passes"] and not fine["cycle"]["passes"]
    assert fine["peak_sample_count"] <= fine["samples"] + 12
    elbow = fine["joints"]["j3_elbow"]
    assert elbow["moving_required_nm"] == pytest.approx(26.16557, abs=.0001)
    # The timestamp comes from an actual new evaluation, between two grid points.
    assert .14 < elbow["moving_peak_time_s"] < .175
    assert fine["duration_interval"]["min_duration_s"] > .7
    assert fine["joints"]["j3_elbow"]["cycle_rms_nm"] == coarse["joints"]["j3_elbow"]["cycle_rms_nm"]
    slower = motion_screen(START, END, .71, limits, refine_peaks=True, **params)["candidate"]
    assert slower["cycle"]["passes"]


def test_return_peak_refinement_replays_independent_reverse_leg():
    result = motion_screen(START, END, 1.5, RATINGS, payload_kg=0., return_duration_s=.7,
                           return_payload_kg=3., refine_peaks=True)
    reverse = motion_screen(END, START, .7, RATINGS, payload_kg=3., refine_peaks=True)
    for name, row in result["joints"].items():
        expected = reverse["joints"][name]
        assert row["return_peak_required_nm"] == pytest.approx(expected["moving_required_nm"], rel=1e-6)
        if row["return_peak_required_nm"]:
            assert row["return_peak_time_s"] == pytest.approx(expected["moving_peak_time_s"], abs=1e-5)


def test_flat_torque_traces_add_no_probes():
    report = motion_screen(START, START, 1., RATINGS, refine_peaks=True, samples=5)
    assert report["peak_sample_count"] == 5


def test_work_splits_linear_power_crossings_without_cancelling_driving_work():
    from projects.manipulator.motion_torque import _shaft_energy
    power = np.array([2., -1., 3.])
    work = _shaft_energy([0., 3., 5.], power, [2., -2., 4.])
    # First zero at 2 s, second at 3.5 s. Integrate each signed triangle.
    assert work == pytest.approx(dict(peak_driving_w=4., peak_braking_w=-2.,
                                      driving_work_j=4.25, braking_work_j=-.75, net_work_j=3.5))


def test_shaft_work_agrees_with_gravity_lift_and_reversed_signed_work():
    from core.assembly import STANDARD_GRAVITY
    # At rest at both ends, the extra point mass changes net work by m*g*delta_y.
    args = dict(start_rad=START, end_rad=END, duration_s=.7, limits_nm=RATINGS, samples=41)
    unloaded = motion_screen(**args, payload_kg=0.)
    loaded = motion_screen(**args, payload_kg=3., return_duration_s=1.4)
    shoulder = loaded["joints"]["j2_shoulder"]
    delta_work = shoulder["outbound_shaft"]["net_work_j"] - unloaded["joints"]["j2_shoulder"]["outbound_shaft"]["net_work_j"]
    assert delta_work == pytest.approx(3 * STANDARD_GRAVITY * 1.2 * np.sin(.4), rel=2e-5)
    assert shoulder["return_shaft"]["net_work_j"] == pytest.approx(-shoulder["outbound_shaft"]["net_work_j"])
    assert shoulder["return_shaft"]["peak_braking_w"] < 0.
    for name, row in loaded["joints"].items():
        if name != "j2_shoulder":
            assert row["outbound_shaft"]["net_work_j"] == row["return_shaft"]["net_work_j"] == 0.


def test_refinement_and_torque_margin_leave_integrated_work_unchanged():
    base = motion_screen(START, END, .7, RATINGS, margin=1., return_payload_kg=0.)
    refined = motion_screen(START, END, .7, RATINGS, margin=2., return_payload_kg=0., refine_peaks=True)
    for j in base["joints"]:
        for leg in ("outbound_shaft", "return_shaft"):
            a, b = base["joints"][j][leg], refined["joints"][j][leg]
            for work in ("driving_work_j", "braking_work_j", "net_work_j"):
                assert a[work] == b[work]
            assert b["peak_driving_w"] >= a["peak_driving_w"]
            assert b["peak_braking_w"] <= a["peak_braking_w"]


def test_whole_arm_peaks_use_concurrent_powers_and_preserve_work_balance():
    from projects.manipulator.motion_torque import _arm_shaft, _shaft_energy
    # A peaks at t=1 and B at t=2. At t=1 B is braking while A drives.
    times = np.array([0., 1., 2., 3.])
    watts = np.array([[0., 0.], [10., -7.], [-2., 9.], [0., 0.]])
    joints = [_shaft_energy(times, p, p) for p in watts.T]
    arm = _arm_shaft(times, watts, times, watts, joints)
    assert sum(j["peak_driving_w"] for j in joints) == 19.
    assert arm["peak_concurrent_driving_w"] == 10.
    assert arm["peak_concurrent_braking_w"] == -7.
    assert arm["peak_concurrent_driving_time_s"] == arm["peak_concurrent_braking_time_s"] == 1.
    assert arm["peak_net_driving_w"] == 7. and arm["peak_net_braking_w"] == 0.
    assert arm["net_work_j"] == pytest.approx(10.)
    assert arm["gross_driving_work_j"] + arm["gross_braking_work_j"] == pytest.approx(10.)


def test_multijoint_cycle_shaft_work_agrees_with_sum_of_legs_and_independent_reverse_motion():
    start, end = [0., -.4, .35, 0., 0., 0.], [.6, .4, -.5, 0., .3, 0.]
    r = motion_screen(start, end, .85, RATINGS, return_duration_s=1.4, return_payload_kg=0.,
                      endpoint_dwells_s=(.2, .4), refine_peaks=True)
    out, back = r["outbound_arm_shaft"], r["cycle"]["return_arm_shaft"]
    assert out["peak_concurrent_driving_w"] == pytest.approx(43.747692)
    assert out["peak_net_driving_w"] == pytest.approx(18.778208)
    assert out["peak_concurrent_driving_w"] < sum(
        j["outbound_shaft"]["peak_driving_w"] for j in r["joints"].values())
    reverse = motion_screen(end, start, 1.4, RATINGS, payload_kg=0., refine_peaks=True)["outbound_arm_shaft"]
    for key in ("gross_driving_work_j", "gross_braking_work_j", "net_work_j"):
        assert back[key] == pytest.approx(reverse[key])
        assert r["cycle"]["shaft_work_j"][key] == pytest.approx(out[key] + reverse[key])
    assert r["cycle"]["shaft_work_j"]["net_work_j"] == pytest.approx(5.2401216)


def test_gross_power_caps_detect_braking_hidden_by_positive_net_power():
    start, end = [0., -.4, .35, 0., 0., 0.], [.6, .4, -.5, 0., .3, 0.]
    args = dict(return_duration_s=1.4, return_payload_kg=0., driving_power_limit_w=45., refine_peaks=True)
    for cap, passed in ((25., False), (26., True)):
        r = motion_screen(start, end, .85, [100.]*6, braking_power_limit_w=cap, **args)
        out = r["outbound_power_screen"]
        assert r["moving_passes"] and out["driving"]["passes"]
        assert r["outbound_arm_shaft"]["peak_net_braking_w"] == 0.
        assert out["braking"]["spare_w"] == pytest.approx(cap - 25.723015)
        assert out["passes"] is passed and r["combined_passes"] is passed
        assert r["cycle"]["return_power_screen"]["passes"]
        assert r["cycle"]["passes"] is passed


def test_braking_cap_can_fail_only_on_return_and_zero_cap_allows_no_motion():
    r = motion_screen(START, END, 1.5, [100.]*6, braking_power_limit_w=0.)
    assert r["outbound_power_screen"]["passes"] and "driving" not in r["outbound_power_screen"]
    assert not r["cycle"]["return_power_screen"]["passes"] and not r["cycle"]["passes"]
    still = motion_screen(START, START, 1., [100.]*6, samples=5, driving_power_limit_w=0.,
                          braking_power_limit_w=0.)
    assert still["outbound_power_screen"]["driving"]["spare_w"] == 0.
    assert still["cycle"]["passes"]


@pytest.mark.parametrize("kwargs", [dict(driving_power_limit_w=-.1), dict(braking_power_limit_w=float("nan")),
                                    dict(driving_power_limit_w=float("inf"))])
def test_invalid_power_cap(kwargs):
    with pytest.raises(ValueError, match="Power limits"):
        motion_screen(START, END, 1., RATINGS, **kwargs)


def test_exact_quintic_acceleration_limits_govern_duration_between_samples():
    limits = [10, 2, 10, 10, 10, 10]
    opts = dict(acceleration_limits_rad_s2=limits, speed_limits_rad_s=[2, 1, 2, 2, 2, 2],
                return_duration_s=1.6, samples=10, driving_power_limit_w=1000.)
    r = motion_screen(START, END, 1.5, RATINGS, **opts)
    interval = r["combined_duration_interval"]
    assert r["moving_passes"] and r["speed_passes"] and not r["combined_passes"]
    assert interval["min_constraint"] == "acceleration"
    assert interval["min_at"]["joint"] == "j2_shoulder"
    u = interval["min_at"]["path_fraction"]
    exact = abs(60*u*(1-u)*(1-2*u)*.8/1.5**2)
    row = r["joints"]["j2_shoulder"]
    assert row["peak_acceleration_rad_s2"] == pytest.approx(exact)
    assert r["joints"]["j1_base_yaw"]["peak_acceleration_rad_s2"] == 0.
    assert row["return_peak_acceleration_rad_s2"] == pytest.approx(exact*(1.5/1.6)**2)
    assert not r["cycle"]["passes"] and r["cycle"]["return_acceleration_passes"]
    boundary = interval["min_duration_s"]
    assert boundary == pytest.approx(1.5196713713)
    assert motion_screen(END, START, boundary, RATINGS, **opts)["cycle"]["passes"]


def test_return_leg_acceleration_and_other_duration_constraints():
    r = motion_screen(START, END, 1.6, RATINGS, return_duration_s=1.5,
                      acceleration_limits_rad_s2=[10, 2, 10, 10, 10, 10])
    assert r["combined_passes"] and not r["cycle"]["return_acceleration_passes"]
    assert not r["cycle"]["passes"]
    free = motion_screen(START, END, 1.6, RATINGS, speed_limits_rad_s=[2, 1, 2, 2, 2, 2],
                         acceleration_limits_rad_s2=[100.]*6)
    assert free["combined_duration_interval"]["min_constraint"] == "speed"


@pytest.mark.parametrize("rates", [[2.]*5, [-1.]*6, [float("inf")]*6])
def test_invalid_acceleration_limits(rates):
    with pytest.raises(ValueError, match="acceleration limits"):
        motion_screen(START, END, 1., RATINGS, acceleration_limits_rad_s2=rates)


def test_jerk_floor_at_endpoint_combines_with_other_caps_and_dwells():
    kwargs = dict(speed_limits_rad_s=[2, 1, 2, 2, 2, 2],
                  acceleration_limits_rad_s2=[10, 2, 10, 10, 10, 10],
                  jerk_limits_rad_s3=[20, 10, 20, 20, 20, 20],
                  return_duration_s=1.8, endpoint_dwells_s=(.5, 1.))
    r = motion_screen(START, END, 1.6, RATINGS, **kwargs)
    assert r["speed_passes"] and r["acceleration_passes"] and r["moving_passes"]
    assert not r["jerk_passes"] and not r["cycle"]["passes"] and r["cycle"]["return_jerk_passes"]
    interval = r["combined_duration_interval"]
    assert interval["min_constraint"] == "jerk"
    assert interval["min_at"] == {"joint": "j2_shoulder", "path_fraction": 0.}
    assert interval["min_duration_s"] == pytest.approx((48./10.)**(1/3))
    assert r["joints"]["j2_shoulder"]["peak_jerk_rad_s3"] == pytest.approx(48./1.6**3)
    assert r["joints"]["j2_shoulder"]["return_peak_jerk_rad_s3"] == pytest.approx(48./1.8**3)
    assert r["joints"]["j5_wrist_pitch"]["peak_jerk_rad_s3"] == 0.
    assert motion_screen(END, START, interval["min_duration_s"], RATINGS, **kwargs)["cycle"]["passes"]


def test_reverse_only_jerk_failure_and_weaker_jerk_constraint():
    r = motion_screen(END, START, 2., RATINGS, return_duration_s=1., jerk_limits_rad_s3=[10.]*6)
    assert r["combined_passes"] and not r["cycle"]["return_jerk_passes"] and not r["cycle"]["passes"]
    weak = motion_screen(START, END, 1.6, RATINGS, jerk_limits_rad_s3=[100.]*6,
                         acceleration_limits_rad_s2=[10, 2, 10, 10, 10, 10])
    assert weak["combined_duration_interval"]["min_constraint"] == "acceleration"


@pytest.mark.parametrize("limits", [[1.]*5, [0.]*6, [float("nan")]*6])
def test_invalid_jerk_limits(limits):
    with pytest.raises(ValueError, match="jerk limits"):
        motion_screen(START, END, 1., RATINGS, jerk_limits_rad_s3=limits)


def test_motor_curve_uses_same_sample_and_rejects_out_of_range_speed():
    from projects.manipulator.motion_torque import _motor_curve_leg
    tau = np.array([8., 1.])
    speed = np.array([0., 1.])
    times = np.array([0., 2.])
    # At motor speeds 0 and 2 rad/s, capacities are 5 and .5 N m.
    # Combining peak torque with peak speed would reject this passing pair.
    r = _motor_curve_leg(tau, speed, times, -2., 5., 2., .5, 1.)
    assert r["passes"] and r["time_s"] == 2. and r["spare_nm"] == 0.
    assert r["motor_speed_rad_s"] == -2. and r["motor_torque_nm"] == -.5
    bad = _motor_curve_leg(tau, speed, times, -2., 5., 1.9, .5, 1.)
    assert bad["status"] == "outside_speed_range" and bad["available_nm"] is None and not bad["passes"]


def test_motor_curve_flags_only_faster_leg_at_same_pose():
    opts = dict(start_rad=[0]*6, end_rad=[0,.5,0,0,0,0], duration_s=.8,
                return_duration_s=1.6, limits_nm=[1000]*6, payload_kg=3., samples=9)
    r = motion_screen(**opts, motor_curves=[("j2_shoulder",-50,1.5,80,.1)])
    curve = r["joints"]["j2_shoulder"]["motor_curve"]
    for leg, speed, t in [("outbound",-58.59375,.4), ("returning",29.296875,.8)]:
        hit = curve[leg]
        assert hit["motor_speed_rad_s"] == pytest.approx(speed) and hit["time_s"] == pytest.approx(t)
        assert hit["available_nm"] == pytest.approx(1.5+(0.1-1.5)*abs(speed)/80)
        assert hit["required_nm"] == pytest.approx(1.3*abs(hit["motor_torque_nm"]))
    assert r["moving_passes"] and not r["combined_passes"] and not r["cycle"]["passes"]
    assert not r["outbound_motor_curve_passes"] and r["cycle"]["return_motor_curve_passes"]
    with pytest.raises(ValueError, match="Motor curve"):
        motion_screen(**opts, motor_curves=[("j2_shoulder",0.,1.5,80,.1)])


@pytest.mark.parametrize("ratio", [-2., 2.])
def test_braking_curve_uses_power_sign_and_retains_primary_curve_at_standstill(ratio):
    from projects.manipulator.motion_torque import _motor_curve_leg

    def sample(torque, velocity, braking):
        return _motor_curve_leg(np.array([torque]), np.array([velocity]), np.array([0.]),
                                ratio, 5., 4., 3., 1., braking)

    for tau, vel in [(4., -1.), (-4., 1.)]:
        hit = sample(tau, vel, (1., 0.))
        assert not hit["passes"] and hit["operating_mode"] == "braking" and hit["available_nm"] == .5
        assert sample(tau, vel, None)["passes"]
    for tau, vel in [(4., 1.), (-4., -1.)]:
        hit = sample(tau, vel, (0., 0.))
        assert hit["operating_mode"] == "driving" and hit["available_nm"] == 4.
    hold = sample(4., 0., (0., 0.))
    assert hold["passes"] and hold["operating_mode"] == "holding" and hold["available_nm"] == 5.


def test_motion_cycle_can_fail_only_the_braking_envelope():
    opts = dict(start_rad=[0]*6, end_rad=[0,.5,0,0,0,0], duration_s=.8,
                return_duration_s=1.6, limits_nm=[1000]*6, payload_kg=3., samples=9,
                motor_curves=[("j2_shoulder",-50,1.5,80,1.)])
    assert motion_screen(**opts)["cycle"]["passes"]
    report = motion_screen(**opts, braking_curves=[("j2_shoulder",.6,.1)])
    hit = report["joints"]["j2_shoulder"]["motor_curve"]["returning"]
    assert report["combined_passes"] and not report["cycle"]["passes"]
    assert hit["time_s"] == 1. and hit["operating_mode"] == "braking"
    assert hit["spare_nm"] == pytest.approx(-.128577773)
    with pytest.raises(ValueError, match="Braking curve"):
        motion_screen(**opts, braking_curves=[("j3_elbow",1.,.5)])


@pytest.mark.parametrize("ratio", [-5., 5.])
def test_directional_efficiency_respects_shaft_power_balance_and_ideal_hold(ratio):
    from projects.manipulator.motion_torque import _motor_curve_leg
    for tau, vel, mode, expected_input_w in [(10., 2., "driving", 25.), (-10., 2., "braking", -14.),
                                             (10., -2., "braking", -14.), (-10., -2., "driving", 25.),
                                             (-10., 0., "holding", 0.)]:
        args = (np.array([tau]), np.array([vel]), np.array([0.]), ratio, 100., 100., 50., 1.)
        hit = _motor_curve_leg(*args, efficiencies=(.8,.7))
        assert hit["operating_mode"] == mode
        motor_w = hit["motor_torque_nm"] * hit["motor_speed_rad_s"]
        assert motor_w == pytest.approx(expected_input_w)
        assert motor_w - tau*vel >= 0
        if not vel:
            assert hit["motor_torque_nm"] == tau/ratio
        assert _motor_curve_leg(*args) == _motor_curve_leg(*args, efficiencies=(1.,1.))


def test_transmission_efficiency_modifies_motor_curve_and_cycle_verdict():
    opts = dict(start_rad=[0]*6, end_rad=[0,.5,0,0,0,0], duration_s=.8,
                return_duration_s=1.6, limits_nm=[1000]*6, payload_kg=3., samples=9,
                motor_curves=[("j2_shoulder",-50,1.5,80,1.)], braking_curves=[("j2_shoulder",.6,.1)])
    assert not motion_screen(**opts)["cycle"]["passes"]
    r = motion_screen(**opts, transmission_efficiencies=[("j2_shoulder",.8,.7)])
    curve = r["joints"]["j2_shoulder"]["motor_curve"]
    assert r["cycle"]["passes"] and curve["returning"]["spare_nm"] == pytest.approx(.04171579662)
    assert curve["outbound"]["required_nm"] == pytest.approx(.7909112595)
    with pytest.raises(ValueError, match="Transmission efficiency"):
        motion_screen(**opts, transmission_efficiencies=[("j2_shoulder",1.01,1.)])


def test_transmission_work_splits_power_zero_and_balances_motor_and_joint_work():
    from projects.manipulator.motion_torque import _shaft_energy, _transmission_work
    t = np.array([0., 3.])
    p = np.array([2., -4.])
    shaft = _shaft_energy(t, p, p)
    # Piecewise-linear triangles: +1 J driving, -4 J braking. At .5/.75
    # efficiency the motor supplies +2 J and absorbs -3 J, leaving 2 J loss.
    assert _transmission_work(shaft, (.5,.75)) == dict(joint_net_work_j=-3., motor_net_work_j=-1., loss_j=2.)
    assert _transmission_work(shaft, (1.,1.))["loss_j"] == 0.


def test_cycle_transmission_loss_uses_physical_work_and_dwell_time():
    opts = dict(start_rad=[0]*6, end_rad=[0,.5,0,0,0,0], duration_s=.8, return_duration_s=1.6,
                limits_nm=[1000]*6, payload_kg=3., samples=9, motor_curves=[("j2_shoulder",-50,1.5,80,1.),
                ("j3_elbow",30.,1.5,80,1.)], transmission_efficiencies=[("j2_shoulder",.8,.7)])
    base = motion_screen(**opts)
    dwell = motion_screen(**opts, margin=2., endpoint_dwells_s=(.4,.6))
    cycle = dwell["cycle"]["modeled_transmission_loss"]
    assert cycle["joints"] == ["j2_shoulder", "j3_elbow"]
    assert cycle["loss_j"] == base["cycle"]["modeled_transmission_loss"]["loss_j"] == pytest.approx(5.588358727)
    assert cycle["average_w"] == pytest.approx(cycle["loss_j"]/3.4)
    assert base["cycle"]["modeled_transmission_loss"]["average_w"] == pytest.approx(cycle["loss_j"]/2.4)
    for leg in ("outbound", "returning"):
        w = dwell["joints"]["j2_shoulder"]["motor_curve"]["mechanical_work"][leg]
        assert w["loss_j"] == pytest.approx(w["motor_net_work_j"] - w["joint_net_work_j"])


def test_cycle_per_joint_loss_budget_and_dwell_preserve_independent_failures():
    opts = dict(start_rad=[0]*6, end_rad=[0,.5,.1,0,0,0], duration_s=.8, return_duration_s=1.6,
                limits_nm=[1000]*6, payload_kg=3., samples=9,
                motor_curves=[("j2_shoulder",-50,1.5,80,1.), ("j3_elbow",30.,1.5,80,1.)],
                transmission_efficiencies=[("j2_shoulder",.8,.7), ("j3_elbow",.7,.6)])
    base = motion_screen(**opts)
    shoulder, elbow = [base["joints"][j]["motor_curve"]["mechanical_work"]["cycle_loss_j"]
                       for j in ("j2_shoulder","j3_elbow")]
    caps = [("j2_shoulder",shoulder/4.), ("j3_elbow",elbow/5.)]
    r = motion_screen(**opts, transmission_loss_limits_w=caps)
    b = r["cycle"]["transmission_loss_limits"]
    assert not b["passes"] and b["governing_joints"] == ["j3_elbow"]
    assert b["minimum_extra_stationary_dwell_s"] == pytest.approx(2.6)
    replay = motion_screen(**(opts | {"limits_nm":[.01]*6}), transmission_loss_limits_w=caps,
                           endpoint_dwells_s=(b["minimum_extra_stationary_dwell_s"],0.))
    assert replay["cycle"]["transmission_loss_limits"]["passes"] and not replay["cycle"]["passes"]
    no_loss = motion_screen(**(opts | {"transmission_efficiencies":None}), transmission_loss_limits_w=caps)
    b = no_loss["cycle"]["transmission_loss_limits"]
    assert b["passes"] and b["minimum_extra_stationary_dwell_s"] == 0. and b["governing_joints"] == []


@pytest.mark.parametrize("cap",[0.,-1.,float("inf"),float("nan")])
def test_cycle_loss_budget_requires_positive_finite_limit(cap):
    with pytest.raises(ValueError, match="positive finite wattage"):
        motion_screen(START,END,1.,RATINGS,motor_curves=[("j2_shoulder",50,2,80,1)],
                      transmission_loss_limits_w=[("j2_shoulder",cap)])


def test_cycle_deadline_at_multiple_drive_loss_boundary_and_below():
    opts = dict(start_rad=[0]*6, end_rad=[0,.5,.1,0,0,0], duration_s=.8, return_duration_s=1.6,
                limits_nm=[1000]*6, samples=9, endpoint_dwells_s=(.4,.6),
                motor_curves=[("j2_shoulder",-50,1.5,80,1.), ("j3_elbow",30.,1.5,80,1.)],
                transmission_efficiencies=[("j2_shoulder",.8,.7), ("j3_elbow",.7,.6)])
    base = motion_screen(**opts)
    caps = [(j,base["joints"][j]["motor_curve"]["mechanical_work"]["cycle_loss_j"]/period)
            for j,period in [("j2_shoulder",4.),("j3_elbow",5.)]]
    for deadline, feasible in [(5., True), (np.nextafter(5.,0.).item(),False)]:
        cycle = motion_screen(**opts, transmission_loss_limits_w=caps, max_cycle_time_s=deadline)["cycle"]
        plan = cycle["time_budget"]
        assert plan["current_meets_deadline"] and not cycle["passes"]
        assert plan["loss_schedule_feasible"] is feasible
        assert plan["minimum_period_for_loss_limits_s"] == 5.
        assert plan["loss_schedule_slack_s"] == deadline - 5.
        for joint, cap in caps:
            entry = plan["transmission_energy_at_deadline"][joint]
            loss = base["joints"][joint]["motor_curve"]["mechanical_work"]["cycle_loss_j"]
            assert entry == dict(allowable_loss_j=cap*deadline, modeled_loss_j=loss,
                                 required_reduction_j=max(0., loss-cap*deadline))
        assert plan["transmission_energy_at_deadline"]["j2_shoulder"]["required_reduction_j"] == 0.
        assert (plan["transmission_energy_at_deadline"]["j3_elbow"]["required_reduction_j"] == 0.) == feasible
    failed = motion_screen(**(opts | {"limits_nm":[.01]*6}), max_cycle_time_s=5.)["cycle"]
    assert failed["time_budget"]["loss_schedule_feasible"] and not failed["passes"]


def test_deadline_only_honors_existing_dwell_and_current_cycle():
    opts = dict(start_rad=[0]*6, end_rad=[0]*6, duration_s=1., limits_nm=[1000]*6, endpoint_dwells_s=(.25,.75))
    exact = motion_screen(**opts,max_cycle_time_s=3.)["cycle"]
    assert exact["passes"] and exact["time_budget"]["maximum_extra_dwell_s"] == 0.
    late = motion_screen(**opts,max_cycle_time_s=2.5)["cycle"]
    assert not late["passes"] and not late["time_budget"]["current_meets_deadline"]
    assert late["time_budget"]["loss_schedule_slack_s"] == -.5
    with pytest.raises(ValueError,match="Maximum cycle time"):
        motion_screen(**opts,max_cycle_time_s=0.)


def test_deadline_energy_fit_does_not_qualify_late_travel():
    r = motion_screen([0]*6,[0,.5,0,0,0,0],.8,[1000]*6, return_duration_s=1.6, samples=9,
                      motor_curves=[("j2_shoulder",-50,1.5,80,1.)], max_cycle_time_s=2.,
                      transmission_loss_limits_w=[("j2_shoulder",1.)])
    plan = r["cycle"]["time_budget"]
    entry = plan["transmission_energy_at_deadline"]["j2_shoulder"]
    assert entry == dict(allowable_loss_j=2., modeled_loss_j=0., required_reduction_j=0.)
    assert not plan["current_meets_deadline"] and not plan["loss_schedule_feasible"] and not r["cycle"]["passes"]
