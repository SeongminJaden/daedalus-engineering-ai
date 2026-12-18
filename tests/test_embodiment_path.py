import numpy as np
import pytest

from projects.manipulator.embodiment_path import frozen_arms, screen, study


@pytest.fixture(scope="module")
def paths():
    return study()["paths"]


def test_matched_reference_and_time_scaling(paths):
    path = paths[0]
    assert len(path["reference"]) == 13
    for arm in path["designs"]:
        for i, row in enumerate(arm["waypoints"]):
            assert row["solved"] and row["center_error_m"] < 2e-7
            assert row["seed_waypoint"] == (i-1 if i else None)
        slow, fast = arm["schedules"]
        assert slow["status"] == "pass"
        assert fast["status"] == "joint_limit_failure"
        for a,b in zip(slow["joints"],fast["joints"]):
            assert b["speed_rad_s"] == pytest.approx(8*a["speed_rad_s"])
            assert b["acceleration_rad_s2"] == pytest.approx(64*a["acceleration_rad_s2"])


def test_unresolved_waypoints_never_form_replay_trajectory(paths):
    for design in paths[1]["designs"]:
        schedule, = design["schedules"]
        assert schedule["status"] == "unresolved_ik"
        assert schedule["failed_waypoints"] == [w["index"] for w in design["waypoints"] if not w["solved"]]
        assert design["waypoints"][-1]["position_error_m"] > .2
        assert not schedule["joints"]


def test_interior_velocity_extremum():
    arm = next(frozen_arms())[2]
    poses = [dict(index=i, solved=True, q_rad=[i*.1, 0., 0., 0., 0., 0.]) for i in range(2)]
    result = screen(arm, poses, 1., speed_limit=.14)
    assert result["status"] == "joint_limit_failure"
    assert result["joints"][0]["speed_rad_s"] == pytest.approx(.15)
    assert result["joints"][0]["acceleration_rad_s2"] == pytest.approx(.6)
