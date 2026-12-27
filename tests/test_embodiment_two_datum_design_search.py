import pytest
from projects.manipulator import embodiment_two_datum_design_search as study


def test_ranked_choices_and_policy_deduplication():
    report=study.audit()
    evidence=report["evidence"]
    assert evidence["unique_plant_runs"]==4 and len(set(evidence["models"].values()))==2
    for name,selected in (("registered","3.59"),("stress_reserve","3.61"),("torque_reserve","3.59"),("joint_reserves",None)):
        choices=report["scenarios"][name]
        assert all(r["selected"]==selected for r in choices.values())
        for wall in ("3.59","3.61"):
            assert choices["combined"]["designs"][wall]==choices["frozen"]["designs"][wall]
    assert report["scenarios"]["registered"]["frozen"]["feasible"]==["3.59","3.61"]
    joint=report["scenarios"]["joint_reserves"]["frozen"]["designs"]
    assert joint["3.59"]["tasks"]["lattice"]["margins"]["stress_pa"]==pytest.approx(-190.51634588838)
    assert joint["3.61"]["tasks"]["lattice"]["margins"]["requested_nm"]==pytest.approx(-.002595804760238)


def test_missing_and_failed_evidence_never_qualify():
    data=study.inventory()
    model=data["models"]["combined"]
    thin=data["designs"]["3.59"]["policies"][model]
    del thin["lattice"]
    thick=data["designs"]["3.61"]["policies"][model]
    thick["ejector"]["passed"]=False
    result=study.choose(data,model,study.CAPS)
    assert result["selected"] is None
    assert result["designs"]["3.59"]["status"]=="unassessed"
    assert result["designs"]["3.61"]["status"]=="ineligible"
    assert result["designs"]["3.59"]["tasks"]["lattice"]["trace"] is None
    assert study.choose(data,"unobserved_model",study.CAPS)["feasible"]==[]
    thin["lattice"]=dict(status="abstained")
    assert study.choose(data,model,study.CAPS)["designs"]["3.59"]["tasks"]["lattice"]["source_status"]=="abstained"


def test_inclusive_budget_and_invalid_caps():
    data=study.inventory()
    model=data["models"]["frozen"]
    caps=data["designs"]["3.59"]["policies"][model]["lattice"]["measured"]
    assert study.choose(data,model,caps,("lattice",))["selected"]=="3.59"
    with pytest.raises(ValueError):
        study.choose(data,model,dict(study.CAPS,stress_pa=float("nan")))
