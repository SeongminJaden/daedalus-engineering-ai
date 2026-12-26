import json

import pytest

from projects.manipulator import embodiment_raised_triangle_payload_choice as study


def test_exact_regeneration_and_budget_decisions():
    data=study.audit()
    assert (json.dumps(data,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()==study.ARCHIVE.read_bytes()
    ctx=data["contexts"]
    assert ctx["stress_reserve"]["nominal"]["selected"]=="3.5"
    assert ctx["stress_reserve"]["nominal_choice_on_150g"]["status"]=="failed"
    assert ctx["stress_reserve"]["robust"]["selected"]=="4.0"
    assert ctx["registered"]["robust"]["feasible"]==["3.5","4.0"]
    for c in ("torque_reserve","tracking_reserve","mass_plus_stress"):
        assert ctx[c]["robust"]["selected"] is None


def test_missing_and_failed_scenarios_and_no_leakage():
    designs=study.audit()["designs"]
    caps=study.REGISTERED
    before=study.choose(designs,["125"],caps)
    designs["3.5"]["loads"]["150"].pop()
    designs["4.0"]["loads"]["150"][0].update(status="abstained",metrics=None)
    assert study.choose(designs,["125"],caps)==before
    r=study.choose(designs,["125","150"],caps)
    assert r["selected"] is None and r["scores"]["3.5"]["status"]=="unassessed"
    assert "150g/leg1/abstained" in r["scores"]["4.0"]["failures"]


def test_tampered_trace_and_independent_peak_witness():
    h=study.load("raised-triangle-loaded")["routes"]["3.5"]
    route=h["legs"]
    score=study.audit()["contexts"]["registered"]["robust"]["scores"]["3.5"]
    assert max(sample["stress_pa"] for leg in route for sample in leg["run"]["beam"])==score["observed_peaks"]["stress_pa"]
    route[-1]["run"]["trace"][-1]["error_m"]+=1e-5
    with pytest.raises(ValueError,match="trace|Trace"):
        study.summarize(route,h["own_task_start"],[0,2,1],16)
