import json
from pathlib import Path

import pytest

from projects.manipulator.embodiment_demo import load_demo
from projects.manipulator.embodiment_dynamics import assess_motion
from projects.manipulator.embodiment_pilot import _digest
from projects.manipulator.embodiment_rollout import rollout_rows

DATA = Path(__file__).resolve().parents[1] / "docs/physical_ai"


def test_full_inspection_rollout_and_source_linked_dynamics():
    demo = DATA / "embodiment-demo-development-v1.json"
    policy = DATA / "embodiment-policy-v1.json"
    doc, _ = load_demo(demo,"development")
    group = _digest([doc["frame"],doc["units"],doc["samples"]])
    assert "kinematic_rollout" in doc["permitted_use"]
    rows = list(rollout_rows(policy,demo,.05,expected_split="development",accelerations=(8.,)*6))
    dynamics = list(assess_motion(rows,(10.,)*6))
    for name, generated in [("rollout", rows),("dynamics", dynamics)]:
        path = DATA / f"embodiment-development-{name}-v1.jsonl"
        assert [json.loads(line) for line in path.read_text().splitlines()] == generated
        assert len({r["row_id"] for r in generated}) == 84
    for r,d in zip(rows,dynamics):
        assert r["trajectory_group_id"] == group and r["demo_sha256"] == doc["content_sha256"]
        assert d["split"] == r["split"] == "development" and d["source_row_id"] == r["row_id"]
        assert (r["pair_id"],r["design_sha256"]) == (d["pair_id"],d["design_sha256"])
        assert r["time_s"] == pytest.approx(r["step"]*.05)
        assert max(map(abs,r["qd_rad_s"])) <= 1.+1e-12
        assert r["interval_qdd_rad_s2"] is None or max(map(abs,r["interval_qdd_rad_s2"])) <= 8.+1e-12
        assert r["interval_joint_limits_pass"] and r["torque_passes"]
        assert d["static_holding_torque_nm"] == r["static_holding_torque_nm"]
        if r["step"] in (0,27):
            assert d["dynamic_torque_nm"] is None and d["dynamic_passes"] is None
        else:
            assert d["status"] == "interior_estimate" and d["dynamic_passes"]
            assert max(map(abs,d["dynamic_torque_nm"])) <= 10.
    terminal = [r for r in rows if r["terminal"]]
    assert [(r["forearm_change_m"],r["terminal_success"]) for r in terminal] == [(-.02,True),(0.,False),(.02,False)]
    assert all(r["step"]==27 and r["termination_reason"]=="completed" for r in terminal)
    assert all(not r["all_goals_so_far"] for r in rows)
    assert [r["goal_error_m"] for r in rows if r["step"]==0] == pytest.approx([
        .15848383909553534,.1727237515052949,.18801558821987658])
