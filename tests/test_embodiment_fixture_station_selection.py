import pytest

from projects.manipulator import embodiment_fixture_station_selection as s


def row(protocol,p,a=0.,fail=0):
    return dict(role="candidate",protocol=protocol,dwell_failures=fail,max_position_m=p,max_angle_rad=a,complete=True)


def test_selection_frozen_before_evaluation_and_preserves_ties():
    train=[row("early_only",1.),row("blended",2.),row("late_only",1.)]
    test=[row("early_only",4.),row("blended",1.),row("late_only",0.,fail=1)]
    result=s.transfer(s.STATIONS[0],train,s.STATIONS[1],test)
    a,b=result["selected"]
    assert a["selection"]==train[0] and b["selection"]==train[2]
    assert a["regret_vs_best_assessed"]["position_regret_m"]==3.
    assert b["regret_vs_best_assessed"]["extra_dwell_failures"]==1
    assert b["regret_vs_best_assessed"]["position_regret_m"] is None
    assert result["evaluation_benchmark"]==[test[1]]


def test_missing_phase_endpoint_and_duplicate_controls():
    t=s.STATIONS[0]
    def cell(p):
        out=dict(criterion=dict(ever_qualified=False),at_4s=None)
        return dict(task_id=t,role="baseline",velocity_phase=p,early_only=out)
    table=s.station_table(t,[cell(0.)])
    assert not s.select(table)
    r=next(r for r in table if r["role"]=="baseline" and r["protocol"]=="early_only")
    assert r["dwell_failures"]==r["unknown_dwell"]==1 and r["endpoint_count"]==0
    with pytest.raises(ValueError):
        s.station_table(t,[cell(0.),cell(0.)])
    with pytest.raises(ValueError):
        s.station_table(s.STATIONS[1],[cell(0.)])


def test_real_fold_regret_and_reproduction():
    report=s.study()
    assert not report["included_in_policy_scores"]
    for fold in report["folds"]:
        selected,=fold["selected"]
        oracle,=fold["evaluation_benchmark"]
        assert selected["selection"]["role"]=="candidate"
        assert selected["evaluation"]["dwell_failures"]==0
        assert selected["regret_vs_best_assessed"]["position_regret_m"]==pytest.approx(
            selected["evaluation"]["max_position_m"]-oracle["max_position_m"])
