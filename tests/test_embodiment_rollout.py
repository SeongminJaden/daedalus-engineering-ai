from pathlib import Path

import numpy as np
import pytest

from core.assembly import joint_torques
from projects.manipulator.arm import build_arm
from projects.manipulator.embodiment_rollout import rollout_rows
from projects.manipulator.startup_torque import _changed_forearm_length


DATA = Path(__file__).resolve().parents[1]/"docs/physical_ai"
ARGS = (DATA/"embodiment-policy-v1.json",DATA/"embodiment-return-v1.json")


def test_rollout_continuity_fractional_step_speed_and_actual_pose_torque():
    rows = list(rollout_rows(*ARGS,dt=.3,speeds=[.4]*6,limits=[.01]*6))
    for change in (-.02,0.,.02):
        arm = _changed_forearm_length(build_arm(),change)
        group = [r for r in rows if r["forearm_change_m"]==change]
        assert [r["time_s"] for r in group]==[0.,.3,.4,.7,.9,1.2,1.4,1.7,2.,2.3,2.4]
        assert any(r["speed_clipped"] for r in group)
        for a,b in zip(group,group[1:]):
            assert b["q_before_rad"]==a["q_rad"]
            assert max(abs(np.asarray(b["q_rad"])-a["q_rad"]))<=.4*b["elapsed_step_s"]+1e-14
            assert b["static_holding_torque_nm"]==pytest.approx(joint_torques(arm,b["q_rad"],2700.))
        assert group[-1]["terminal"] and not group[-1]["terminal_success"]


def test_default_terminal_negative_and_budget():
    rows = list(rollout_rows(*ARGS))
    assert len({r["row_id"] for r in rows})==75
    ends = [r for r in rows if r["terminal"]]
    assert len(ends)==3 and all(not r["terminal_success"] for r in ends)
    assert len({r["pair_id"] for r in rows})==25
    outside = [r for r in rows if r["time_s"]==1.4]
    assert len(outside)==3 and all(r["command_status"]=="outside_reach_bound" for r in outside)
    assert all(r["q_before_rad"]==r["q_rad"] for r in outside)
    fast = [r for r in rollout_rows(*ARGS,speeds=[4.]*6) if r["terminal"]]
    assert len(fast)==3 and all(r["terminal_success"] and not r["all_goals_so_far"] for r in fast)
    assert {r["pair_id"] for r in ends}=={r["pair_id"] for r in fast}
    with pytest.raises(ValueError,match="permission"):
        next(rollout_rows(ARGS[0],DATA/"embodiment-demo-v1.json"))
    with pytest.raises(ValueError,match="2000"):
        list(rollout_rows(*ARGS,dt=1e-6))


def test_acceleration_integration_and_paired_speed_only_control():
    options = dict(dt=.3,speeds=(4.,)*6)
    baseline = list(rollout_rows(*ARGS,**options))
    limited = list(rollout_rows(*ARGS,**options,accelerations=(8.,)*6))
    assert [r["pair_id"] for r in baseline]==[r["pair_id"] for r in limited]
    assert {r["run_id"] for r in baseline}.isdisjoint(r["run_id"] for r in limited)
    assert any(r["acceleration_clipped"] for r in limited)
    for row in limited:
        h = row["elapsed_step_s"]
        if not h:
            assert row["qd_rad_s"]==[0]*6
            continue
        before = np.array(row["qd_before_rad_s"])
        after = np.array(row["qd_rad_s"])
        assert max(abs(after))<=4.+1e-12
        assert max(abs(after-before))<=8*h+1e-12
        assert row["q_rad"]==pytest.approx(np.array(row["q_before_rad"])+(after+before)*h/2)
        assert row["interval_joint_limits_pass"]


def test_braking_law_reserves_stopping_distance_and_requires_limits():
    from projects.manipulator.embodiment_rollout import _braking_velocity
    delta = np.array([.3,-.3])
    initial = np.array([.4,-.4])
    final = _braking_velocity(delta,initial,.1,[2.,2.],[8.,8.])
    assert (np.abs(initial+final)*.05+final**2/4)==pytest.approx(abs(delta))
    with pytest.raises(ValueError,match="acceleration limits"):
        next(rollout_rows(*ARGS,braking=True))


def test_braking_and_velocity_share_interval_and_integration():
    args = dict(dt=.3,speeds=(4.,)*6,accelerations=(8.,)*6)
    baseline = list(rollout_rows(*ARGS,**args))
    braking = list(rollout_rows(*ARGS,**args,braking=True))
    assert [r["pair_id"] for r in baseline]==[r["pair_id"] for r in braking]
    assert any(a["q_rad"]!=b["q_rad"] for a,b in zip(baseline,braking))
    for a,b in zip(baseline,braking):
        assert a["run_id"]!=b["run_id"]
        for r in (a,b):
            v0,v1 = np.array(r["qd_before_rad_s"]),np.array(r["qd_rad_s"])
            h = r["elapsed_step_s"]
            assert r["q_rad"]==pytest.approx(np.array(r["q_before_rad"])+(v0+v1)*h/2)
            assert max(abs(v1-v0))<=8*h+1e-12
