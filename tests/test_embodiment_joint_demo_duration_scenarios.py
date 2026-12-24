import pytest
from projects.manipulator import embodiment_joint_demo_duration_scenarios as model


def option(name, counts, status="pass"):
    return dict(option_id=name, robust_status=status, scheduled_duration_s=.3, terminal_error_m=.001,
                peak_applied_nm=4., peak_root_stress_pa=100000., peak_tip_displacement_m=.5e-6,
                by_scenario={n:{"timed_passes":x} for n,x in zip(("loose","tight"),counts)})


def test_frontier_keeps_count_tradeoffs_and_exact_ties():
    rows = [option("a",[3,1]),option("b",[2,2]),option("a-tie",[3,1]),
            option("dominated",[2,1]),option("unassessed",[3,3],"unassessed")]
    assert model.frontier(rows) == ["a","a-tie","b"]


def source_option(key, status):
    return dict(option_id=key, design_sha256="design",parent_run_sha256=key,issued_commands=0,
                termination=None,rejected_control={"status":"source_rejected"}, checks={"timed_pass_count":None},
                initial={"time_s":0.},timed=[{"status":"blocked_suffix"}], timed_passes=0,timed_assessed=0,
                status=status, **{k:0. for k in model.OBJECTIVES})


def prepare(monkeypatch, *, change_id=False, drop=False):
    def decision(path, **limits):
        tight = limits["max_goal_error_m"] < .01
        entries=[source_option("same", "fail" if tight else "pass"), source_option("blocked","unassessed")]
        if tight and change_id:
            entries[0]["parent_run_sha256"]="changed"
        if tight and drop:
            entries.pop()
        return dict(options=entries,nondominated=[],lineage={},duration_task_sha256="task")
    monkeypatch.setattr(model.decision,"screen",decision)


def test_one_failed_scenario_excludes_option_and_preserves_unknowns(monkeypatch):
    prepare(monkeypatch)
    scenarios={"baseline":model.BASE,"tight":model.EXAMPLE["fine_position"]}
    r=model.screen("unused",scenarios)
    same,blocked=r["options"]
    assert same["failed_scenarios"]==["tight"] and same["robust_status"]=="fail"
    assert same["by_scenario"]["baseline"]["status"]=="pass"
    assert blocked["robust_status"]=="unassessed" and blocked["unassessed_scenarios"]==["baseline","tight"]
    assert blocked["by_scenario"]["tight"]["timed"]==[{"status":"blocked_suffix"}]
    assert r["robust_nondominated"]==[]
    assert r==model.screen("unused",dict(reversed(list(scenarios.items()))))


@pytest.mark.parametrize("fault",["change_id","drop"])
def test_mismatched_source_join_rejected(monkeypatch,fault):
    prepare(monkeypatch,**{fault:True})
    with pytest.raises(ValueError,match="Different candidate|roster mismatch"):
        model.screen("unused",{"baseline":model.BASE,"tight":model.EXAMPLE["fine_position"]})


def test_corrupted_duration_file_or_incomplete_scenarios(tmp_path):
    path=tmp_path/"wrong.json"
    path.write_text("{}")
    with pytest.raises(ValueError,match="hash mismatch"):
        model.screen(path,model.EXAMPLE)
    with pytest.raises(ValueError,match="five limits"):
        model.screen(path,{"missing":{"max_goal_error_m":.001}})
