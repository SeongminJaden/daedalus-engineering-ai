import numpy as np
import pytest
from core.assembly import forward_kinematics
from projects.manipulator import embodiment_lateral_rotor_commission as study


def test_failed_gate_blocks_all_downstream_work():
    row = study.task_after_release(False,None,None,None,None,None,None,None,None)
    assert row == dict(status="blocked_commissioning",request=None,decision=None,ik=None,run=None)


@pytest.fixture(scope="module")
def report():
    return study.audit()


def test_movement_clock_and_hold_continuity(report):
    motion = report["movement"]
    assert [s["tick"] for s in motion["trace"]] == list(range(65))
    assert motion["trace"][0]["qd_rad_s"] == [0.]*6
    assert sum(bool(s["command"]["clipped_joints"]) for s in motion["trace"] if s["command"]) == motion["clipped_commands"]
    assert max(s["stress_pa"] for s in motion["beam"]) == motion["stress_pa"]
    expected_hold = all(motion["checks"][k] for k in study.MOTION_GATES)
    hold = report["hold"]
    assert (hold is not None) == expected_hold
    if hold:
        assert len(hold["trace"]) == 17
        assert all(hold["trace"][0][k]==motion["trace"][-1][k] for k in study.STATE)
        assert all(t["reference_q_rad"]==motion["trace"][-1]["reference_q_rad"] for t in hold["trace"])
        assert report["released"] == all(hold["checks"].values())
    assert report["zero_control"]["task_pass"] is True


def test_release_uses_actual_state_and_observation(report):
    if not report["released"]:
        assert report["task"]["status"] == "blocked_commissioning"
        return
    state = report["hold"]["trace"][-1]
    assert np.max(np.abs(state["qd_rad_s"])) == report["hold"]["terminal_speed_rad_s"]
    arm = study.source.radial.bc._changed_forearm_length(study.source.radial.bc.build_arm(),-.02)
    arm = study.source.transfer.wall.section_arm(arm,(40,80,3.5))
    task = report["task"]
    assert task["request"]["tool_xyz"] == forward_kinematics(arm,state["q_rad"]).tool_position().tolist()
    assert task["request"]["goal_xyz"] == list(study.transfer.GOAL_M)
    if task["run"]:
        assert all(task["run"]["trace"][0][k]==state[k] for k in study.STATE)
        assert task["run"]["passed"] == all(task["run"]["checks"].values())
