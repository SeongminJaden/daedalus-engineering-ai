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
