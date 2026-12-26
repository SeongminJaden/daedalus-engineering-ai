import math
import pytest
from projects.manipulator import embodiment_indicator_operating_envelope as study


def test_robust_choice_and_censored_preferred_option():
    reports=study.audit()["studies"]
    standard=reports["standard"]
    robust=reports["stress_and_fast"]
    assert standard["selected"]==standard["options"][1]["id"]
    assert robust["selected"]==robust["options"][2]["id"]
    assert robust["unresolved_preferred_options"]==[robust["options"][0]["id"]]
    assert robust["options"][1]["conditions"]["fast"]["margins"]["deadline_s"]==-.25
    assert robust["options"][3]["conditions"]["fast"]["execution_status"]=="unknown_execution"
    opposing=reports["opposing_reserves"]
    assert opposing["selected"] is None and opposing["conclusion"]=="unresolved"
    assert opposing["options"][2]["conditions"]["torque_reserve"]["violated"]==["requested_nm"]


def test_exact_inclusive_stress_boundary_and_known_deadline_failure():
    catalog,keys=study.observed.inventory()
    rec=catalog[1]
    peak=rec["physics"]["metrics"]["stress_pa"]
    def run(**limits):
        return study.decide(catalog,keys,rec["goal_m"],{"case":dict(study.LIMITS,**limits)})
    assert run(stress_pa=peak)["options"][1]["status"]=="eligible"
    assert run(stress_pa=math.nextafter(peak,0.))["options"][1]["status"]=="ineligible"
    assert run(deadline_s=1.)["conclusion"]=="no_feasible_option"
    with pytest.raises(ValueError):
        run(stress_pa=float("nan"))


def test_abstention_remains_distinct_from_failed_execution():
    catalog,keys=study.observed.inventory()
    r=study.decide(catalog,keys,catalog[0]["goal_m"],{"standard":study.LIMITS})
    assert r["conclusion"]=="no_feasible_option" and r["selected"] is None
    for option in r["options"]:
        condition=option["conditions"]["standard"]
        assert condition["execution_status"]=="abstained"
        assert option["trace_sha256"] is None and condition["margins"]["stress_pa"] is None
