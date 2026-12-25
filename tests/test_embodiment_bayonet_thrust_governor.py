import json

import numpy as np
import pytest

from projects.manipulator import embodiment_lateral_rotor_commission as commission
from projects.manipulator import embodiment_bayonet_thrust_governor as study


def test_exact_archive_and_prefix_block():
    result = study.audit()
    assert (json.dumps(result, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n").encode() == study.ARCHIVE.read_bytes()
    blocked, = [c for c in result["cases"].values() if c["status"] == "blocked_by_prefix"]
    assert blocked["conditions"] is blocked["interval"] is None


def test_signed_bounds_zero_slopes_and_infeasible_hold():
    interval = study.thrust_interval([1., -1.], [2., -4.], 2., 5.)
    assert interval["bounds_n"] == [-.75, .25]
    for gravity, slopes, status in (([2.], [0.], "empty_interval"), ([2.], [1.], "zero_thrust_hold_infeasible"),
                                    ([1.], [1.], "no_positive_thrust"), ([2., 2.], [-1., 1.], "empty_interval")):
        limits = study.thrust_interval(gravity, slopes, 1., 3.)
        assert limits["status"] == status
        assert study.simulate({}, .75, {}, limits) is None


def test_command_feasibility_and_limit_does_not_relabel_task_success():
    parent = study.parent.source.radial.previous.pinned(study.parent.ARCHIVE, study.SHA)
    old, = [c["contact"] for c in parent["cases"].values() if c["contact"]]
    c, = [c for c in json.loads(study.ARCHIVE.read_bytes())["cases"].values() if c["conditions"]]
    g, j = np.asarray(old["gravity_holding_nm"]), np.asarray(old["normal_jacobian"])
    lo, hi = c["interval"]["bounds_n"]
    assert np.max(np.abs(g+j*(hi+1e-6))) > 3.5
    for condition in c["conditions"].values():
        run = condition["run"]
        u = np.array([s["command_n"] for s in run["samples"][:-1]])
        assert np.all((u >= lo) & (u <= hi))
        assert np.max(np.abs(g + np.outer(u,j)),axis=0) == pytest.approx(run["peak_joint_torques_nm"])
        assert run["samples"][0]["position_m"] == old["initial_signed_depth_m"]
        assert run["samples"][0]["velocity_m_s"] == old["initial_normal_speed_m_s"]
        assert run["governed_task_and_torque_pass"] and not run["raw_task_and_torque_pass"]
        assert not run["original_guarded_force_pass"]


def test_nonbinding_interval_matches_previous_servo():
    parent = study.parent.source.radial.previous.pinned(study.parent.ARCHIVE, study.SHA)
    contact, = [c["contact"] for c in parent["cases"].values() if c["contact"]]
    protocol = study.parent.source.radial.previous.pinned(study.parent.control.ARCHIVE, study.parent.CONTROL_SHA)
    result = study.simulate(contact, .75, protocol, dict(status="available", bounds_n=[-3., 3.]))
    assert result["samples"] == contact["conditions"]["nominal"]["samples"]
