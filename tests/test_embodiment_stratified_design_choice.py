import copy
import pytest
from projects.manipulator import embodiment_stratified_design_choice as study


def test_mandatory_task_choices_and_censoring():
    r=study.audit()
    assert r["evidence"]["unique_plant_runs"]==6
    expected=dict(high_only="3.59",three_required="3.59",stress_reserve="3.61",torque_and_stress=None,all_four=None)
    for name,selected in expected.items():
        assert r["decisions"][name]["combined"]["selected"]==selected
        assert r["decisions"][name]["frozen"]["selected"] is None
    for wall in ("3.59","3.61"):
        for label in ("frozen","combined"):
            low=r["decisions"]["all_four"][label]["designs"][wall]["tasks"]["height_45"]
            assert low["source_status"]=="forecast_withheld" and low["status"]=="unassessed"
            assert low["trace"] is None and all(v is None for v in low["margins"].values())
        high=r["decisions"]["all_four"]["frozen"]["designs"][wall]["tasks"]["height_95"]
        assert high["source_status"]=="abstained" and high["trace"] is None
    assert r["decisions"]["stress_reserve"]["combined"]["designs"]["3.59"]["tasks"]["height_95"]["margins"]["stress_pa"]<0


def test_withholding_and_physical_failure_remain_distinct():
    root=study.io.choice.ROOT
    src=study.io.read(root,study.STRATA)
    state=study.io.read(root,study.prior.RELEASES["3.59"])["release"]
    model=src["registration"]["body"]["combined_model_sha256"]
    def extract(h):
        c=src["cases"][h]
        row=copy.deepcopy(c["rows"][0])
        d=row["policies"]["combined"]
        return row,d,row["executions"][d["execution"]],c["registration"]
    row,d,w,reg=extract("45")
    d["physical_passed"]=w["assessment"]["passed"]=True
    with pytest.raises(ValueError,match="Unexecuted"):
        study.outcome(d,row,model,reg["body"],reg["sha256"],state)
    row,d,w,reg=extract("95")
    d["physical_passed"]=w["assessment"]["passed"]=False
    cell=study.outcome(d,row,model,reg["body"],reg["sha256"],state)
    assert cell["status"]=="physical_failure" and cell["trace"] and cell["passed"] is False
    w["run"]["trace"][-1]["error_m"]+=.001
    with pytest.raises(ValueError,match="trace"):
        study.outcome(d,row,model,reg["body"],reg["sha256"],state)


def test_missing_required_record_never_becomes_a_choice():
    data=study.audit()["evidence"]
    model=data["models"]["combined"]
    for d in data["designs"].values():
        del d["policies"][model]["height_95"]
    selection=study.prior.choose(data,model,study.prior.CAPS,("height_95",))
    assert selection["feasible"]==[] and all(r["status"]=="unassessed" for r in selection["designs"].values())
