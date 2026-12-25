import json
import pytest
from projects.manipulator import embodiment_rail_sequence as study
from core.assembly import forward_kinematics


def test_abort_leaves_second_unqueried():
    calls=[]
    def failed(state,goal):
        calls.append(goal)
        return dict(status="ik_failed",run=None)
    rows=study.sequence({},failed)
    assert calls==[study.SITES[0][1]]
    assert rows[1]["status"]=="blocked" and rows[1]["outcome"] is None and rows[1]["start"] is None


def test_reject_false_completion():
    with pytest.raises(ValueError,match="unverified"):
        study.sequence({},lambda s,g:dict(status="passed",run=None))


def test_exact_output_and_independent_second_observation():
    report=study.audit()
    assert (json.dumps(report,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()==study.ARCHIVE.read_bytes()
    donor=study.source.radial.bc._changed_forearm_length(study.source.radial.bc.build_arm(),-.02)
    arm=study.source.transfer.wall.section_arm(donor,(40,80,3.5))
    for case in report["cases"].values():
        first,second=case["legs"]
        assert first["deadline_s"]==.5 and second["deadline_s"]==1.
        if first["status"]=="passed":
            terminal=first["outcome"]["run"]["trace"][-1]
            assert second["start"]=={k:terminal[k] for k in study.STATE}
            tool=forward_kinematics(arm,terminal["q_rad"]).tool_position().tolist()
            assert second["outcome"]["request"]["tool_xyz"]==tool
        for row in case["legs"]:
            outcome=row["outcome"]
            if outcome and outcome["run"]:
                run=outcome["run"]
                assert study.source.digest(run["trace"])==run["trace_sha256"]
                assert run["checks"]["tracking"]==(run["terminal_error_m"]<=report["limits"]["goal_limit_m"])
                assert (row["status"]=="passed")==all(run["checks"].values())
