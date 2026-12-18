import math
import pytest
from core.assembly import forward_kinematics
from projects.manipulator.arm import build_arm
from projects.manipulator.embodiment_ik import retarget_rows
from projects.manipulator.embodiment_pilot import pilot_rows
from projects.manipulator.startup_torque import _changed_forearm_length


def test_paired_fk_replay_and_short_arm_exclusion():
    records = list(retarget_rows())
    frozen = {r["row_id"]:r for r in pilot_rows((0.,.02,-.02))}
    assert len(records)==len({r["row_id"] for r in records})==15
    for row in records:
        source = frozen[row["source_row_id"]]
        assert row["pair_id"]==source["pair_id"] and row["target_m"]==source["reference_target_m"]
        assert row["design_sha256"] == source["design_sha256"]
        arm = _changed_forearm_length(build_arm(),row["forearm_change_m"])
        assert arm.within_limits(row["retarget_q_rad"],tol=0)
        residual = math.dist(row["target_m"],forward_kinematics(arm,row["retarget_q_rad"]).tool_position())
        assert residual==pytest.approx(row["retarget_error_m"])
        assert row["success"]==(residual<=.005 and min(row["output_headroom_nm"])>=0)
    assert [sum(r["success"] for r in records if r["forearm_change_m"]==d) for d in (-.02,0,.02)]==[2,5,5]
    assert records[0]["position_status"]=="outside_reach_bound" and records[0]["iterations_used"]==0


def test_unresolved_and_torque_failure_are_distinct():
    rows = list(retarget_rows((0.,.02),1e-9,[.01]*6,1))
    assert rows[0]["position_status"]=="reached" and not rows[0]["torque_passes"]
    assert rows[1]["position_status"]=="unresolved" and rows[1]["iterations_used"]==2
    with pytest.raises(ValueError):
        list(retarget_rows(iterations=0))
