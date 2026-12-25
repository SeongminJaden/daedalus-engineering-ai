import json

import pytest
from projects.manipulator import embodiment_lateral_commissioned_drive_transfer as study


def test_training_and_development_overlap_rejected():
    base = dict(episodes=[dict(samples=[dict(goal_xyz=[1,2,3])])])
    adapted = dict(training=dict(rows=[dict(goal_xyz=[4,5,6])]),heldout_task=dict(independent_sites_m=[[7,8,9]]))
    for goal in ([1,2,3],[4,5,6],[7,8,9],study.transfer.GOAL_M):
        with pytest.raises(ValueError,match="overlaps"):
            study.verify_goal(goal,adapted,base)


def test_missing_release_and_forged_trace_rejected():
    with pytest.raises(ValueError,match="release"):
        study.release_state(dict(released=False),[])
    h = dict(checks=dict(tracking=True),trace=[{}],trace_sha256="incorrect")
    with pytest.raises(ValueError,match="trace"):
        study.release_state(dict(released=True,hold=h,movement=h),["incorrect","incorrect"])


def test_regeneration_and_achieved_start_alignment():
    report = study.audit()
    encoded = json.dumps(report,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n"
    assert encoded.encode()==study.ARCHIVE.read_bytes()
    assert report["task"]["goal_m"]==[.45,.207,.02]
    states = set()
    for part,outcome in report["outcomes"].items():
        states.add(outcome["start_sha256"])
        task = outcome["task"]
        assert task["request"]["goal_xyz"]==report["task"]["goal_m"]
        if task["run"] is None:
            assert report["rows"][part]["task_error_m"] is None
            continue
        run = task["run"]
        assert all(run["trace"][0][k]==outcome["start"][k] for k in study.commission.STATE)
        assert run["terminal_error_m"]==run["trace"][-1]["error_m"]
        assert run["checks"]["tracking"]==(run["terminal_error_m"]<=report["limits"]["goal_limit_m"])
        assert run["passed"]==all(run["checks"].values())
    assert len(states)==2
