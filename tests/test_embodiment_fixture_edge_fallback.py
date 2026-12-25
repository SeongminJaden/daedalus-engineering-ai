import json
import pytest

from projects.manipulator import embodiment_fixture_edge_fallback as study


def test_dispatch_only_on_valid_abstention():
    assert study.fallback_decision({"status":"passed"},None,None) is None
    assert study.fallback_decision({"status":"failed"},None,None) is None
    bad = dict(status="abstained",decision=dict(command_m=[0,0,0]),run=None,ik=None)
    with pytest.raises(ValueError,match="abstention"):
        study.fallback_decision(bad,None,None)


def test_known_teacher_request():
    teacher = study.source.radial.bc.teacher()
    req = dict(tool_xyz=[.4,.1,.02],goal_xyz=[.46,.21,.03])
    ab = dict(status="abstained",decision=dict(command_m=None),run=None,ik=None)
    decision = study.fallback_decision(ab,req,teacher)
    assert decision["command_m"]==req["goal_xyz"] and decision["teacher_sha256"]==teacher["content_sha256"]
    with pytest.raises(ValueError,match="teacher"):
        study.fallback_decision(ab,req,dict(teacher,gain=.9))


def test_reproduction_and_no_overwrite_of_policy_runs():
    result = study.audit()
    assert (json.dumps(result,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()==study.ARCHIVE.read_bytes()
    for part,c in result["cases"].items():
        assert result["original"]["octant"]["rows"][part]["passes"]==2
        sites = c["sites"]
        assert [name for name,s in sites.items() if s["new_execution"] is not None]==["far_lug"]
        far = sites["far_lug"]
        assert far["original_status"]=="abstained" and far["command_source"]=="deterministic_teacher"
        assert far["new_execution"]["decision"]["teacher_sha256"]==result["teacher"]["content_sha256"]
        group = result["supervisor"]["rows"][part]
        assert group["denominator"]==3 and group["passes"]==sum(s["summary"]["status"]=="eligible" for s in sites.values())
        if far["new_execution"]["run"]:
            run = far["new_execution"]["run"]
            assert run["checks"]["tracking"]==(run["terminal_error_m"]<=result["limits"]["goal_limit_m"])
