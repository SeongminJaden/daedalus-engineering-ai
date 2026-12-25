import json
import pytest
from projects.manipulator import embodiment_rail_start_comparison as study


def task(branch="frozen_radial"):
    step = dict(command=dict(requested_nm=[1.]*6))
    return dict(status="passed",decision=dict(branch=branch),run=dict(checks=dict(completed=True),
                trace=[step],terminal_error_m=.0005))


def test_policy_and_mass_constraints():
    teacher = task("deterministic_teacher_fallback")
    assert study.screen(teacher,teacher,1.,1.,1,False)["status"]=="eligible"
    assert study.screen(teacher,teacher,1.,1.,1,True)["status"]=="ineligible"
    assert study.screen(teacher,task(),1.,1.,1,True)["status"]=="eligible"
    assert study.screen(teacher,task("unknown"),1.,1.,1,True)["status"]=="unknown"
    assert study.screen(teacher,None,1.,None,1,False)["status"]=="unknown"
    with pytest.raises(ValueError,match="mass"):
        study.screen(teacher,teacher,1.,-1.,1,False)


def test_achieved_state_vs_release_and_exact_regeneration():
    report = study.audit()
    assert (json.dumps(report,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()==study.ARCHIVE.read_bytes()
    assert report["independent_return_s"] is None
    seq = study.source.radial.previous.pinned(study.rail.ARCHIVE,study.SHA)
    for part,case in report["cases"].items():
        first,second = seq["cases"][part]["legs"]
        independent = case["independent_exit"]
        assert case["independent_request"]["goal_xyz"]==case["sequential_exit"]["request"]["goal_xyz"]
        assert case["independent_request"]["tool_xyz"]!=case["sequential_exit"]["request"]["tool_xyz"]
        if independent["run"]:
            assert all(independent["run"]["trace"][0][k]==first["start"][k] for k in study.rail.STATE)
            assert independent["run"]["trace"][-1]["tick"]==16
        assert case["sequential_exit"]["metrics"]["trace_sha256"]==second["outcome"]["run"]["trace_sha256"]
