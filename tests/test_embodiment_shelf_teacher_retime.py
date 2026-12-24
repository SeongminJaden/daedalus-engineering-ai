import hashlib
import json
import math

import pytest
from core.assembly import forward_kinematics
from projects.manipulator import embodiment_shelf_teacher_retime as study


def test_exact_baseline_and_shifted_reference():
    report=json.loads(study.ARCHIVE.read_bytes())
    base=json.loads(study.supervisor.ARCHIVE.read_bytes())
    for f,sha in report["sources"].items():
        assert hashlib.sha256((study.ARCHIVE.parent/f).read_bytes()).hexdigest()==sha
    first=report["sites"][0]
    old=base["sites"][0]
    for field in ("goal_m","request","decision","command_source","command_m","ik"):
        assert old[field]==first[field]
    for field in ("q_rad","qd_rad_s","reference_q_rad"):
        assert first["run"]["start"][field]==base["initial_state"][field]
    assert report["baseline_statuses"]==["failed","blocked"] and report["baseline_deadlines_s"]==[3.,3.5]
    assert [s["deadline_s"] for s in report["sites"]]==[3.125,3.625]
    run=first["run"]
    knots=[base["initial_state"]["reference_q_rad"],first["ik"]["retarget_q_rad"]]
    refs=[dict(time_s=i/32,reference_q_rad=study.physics.loaded.reference(knots,[20],i)[0].tolist()) for i in range(21)]
    assert study.prior.source.bc._digest(refs)==run["references_sha256"]


def test_old_clock_fk_and_conditional_second_leg():
    r=json.loads(study.ARCHIVE.read_bytes())
    arm=study.supervisor.shelf.transfer.wall.section_arm(study.prior.source.bc._changed_forearm_length(
        study.prior.source.bc.build_arm(),-.02),(40,80,3.5))
    first,second=r["sites"]
    early=first["run"]["original_deadline_state"]
    assert early["tick"]==16 and early["time_s"]==.5
    for state in (early,first["run"]["terminal"]):
        assert state["task_error_m"]==pytest.approx(math.dist(forward_kinematics(arm,state["q_rad"]).tool_position(),first["goal_m"]))
    if first["status"]!="passed":
        assert second["status"]=="blocked" and second["request"] is None and second["run"] is None
    else:
        assert second["request"]["tool_xyz"]==forward_kinematics(arm,first["run"]["terminal"]["q_rad"]).tool_position().tolist()
        if second["run"]:
            for k in ("q_rad","qd_rad_s","reference_q_rad"):
                assert second["run"]["start"][k]==first["run"]["terminal"][k]
