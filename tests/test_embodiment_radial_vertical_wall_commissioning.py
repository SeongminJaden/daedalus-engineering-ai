import json
import hashlib
import math

import pytest
from core.assembly import forward_kinematics
from projects.manipulator import embodiment_radial_vertical_wall_commissioning as study


def test_published_archive_digest():
    path = study.prefix.ARCHIVE.with_name("embodiment-radial-vertical-wall-commissioning-v1.json")
    assert hashlib.sha256(path.read_bytes()).hexdigest() == "8de9d8934fc7d532d30bd4dd1c592e36bec57a8947b85c34897b883370f5426b"


def test_commissioning_and_feedback():
    result=study.audit()
    src=json.loads(study.prefix.ARCHIVE.read_bytes())
    assert result["static_path_sha256"]==study.prefix.timing.digest(src["static_preparation"])
    assert result["initial_rest_rad"]==src["folded_rest_rad"]
    assert result["movement"]["initial"]["q_rad"]==src["folded_rest_rad"]
    assert result["movement"]["initial"]["qd_rad_s"]==[0.]*6
    if result["hold"]:
        assert all(result["movement"]["terminal"][k]==result["hold"]["start"][k] for k in study.STATE)
    robot=study.paths.transfer.wall.section_arm(study.paths.radial.bc._changed_forearm_length(study.paths.radial.bc.build_arm(),-.02),(40,80,4))
    state=result["achieved_handoff"]
    if state:
        assert all(state[k]==result["hold"]["terminal"][k] for k in study.STATE)
        assert state != src["prescribed_start"]
    for i,row in enumerate(result["sites"]):
        assert row["scheduled_deadline_s"]==2.5+sum(sum(p) for p in study.PERIODS[:i+1])/32
        if state is None:
            assert row["status"]=="blocked" and row["request"] is row["movement"] is None
            continue
        assert row["request"]["tool_xyz"]==forward_kinematics(robot,state["q_rad"]).tool_position().tolist()
        if row["movement"]:
            assert all(state[k]==row["movement"]["start"][k] for k in study.STATE)
            actual=forward_kinematics(robot,row["terminal"]["q_rad"]).tool_position()
            assert math.dist(actual,row["goal_m"])==pytest.approx((row["hold"] or row["movement"])["metrics"]["error_m"],abs=1e-12)
        state=row["terminal"] if row["status"]=="passed" else None
    assert result["route_pass"]==all(s["status"]=="passed" for s in result["sites"])


def test_failed_movement_blocks_hold_and_policy(monkeypatch):
    def forbidden(*args,**kwargs):
        pytest.fail("Unexpected successor after movement failure")
    monkeypatch.setattr(study.commission.settled.prep,"run",lambda *args:dict(checks={k:k!="stress_pa" for k in study.commission.MOVEMENT_GATES}))
    monkeypatch.setattr(study.commission.settled,"phase",forbidden)
    monkeypatch.setattr(study,"execute",forbidden)
    report=study.audit()
    assert report["hold"] is report["achieved_handoff"] is None
    assert report["commissioning_block_reason"]=="moving_preparation_failed"
    assert [r["status"] for r in report["sites"]]==["blocked"]*6


def test_changed_static_preparation_refused(monkeypatch):
    monkeypatch.setattr(study.prefix,"path_rows",lambda *args:dict(summary=dict(sampled_pass=True),samples=[]))
    with pytest.raises(ValueError,match="Static preparation"):
        study.audit()
