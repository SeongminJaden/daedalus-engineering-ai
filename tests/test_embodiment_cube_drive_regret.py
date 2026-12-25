import copy
import json
import pytest
from projects.manipulator import embodiment_cube_drive_regret as study


def test_round_trip_and_no_reselection(monkeypatch):
    def forbidden(*args,**kwargs):
        pytest.fail("Post-hoc comparison cannot reselect or simulate")
    monkeypatch.setattr(study.dataset.selection,"choose",forbidden)
    monkeypatch.setattr(study.dataset.selection.replay,"audit",forbidden)
    report=study.audit()
    assert study.dataset.encoded(report).encode()==study.ARCHIVE.read_bytes()
    choice=report["decisions"]["lower_torque"]
    assert choice["chosen_evaluation_id"] not in choice["eligible_ids"]
    assert {report["candidates"][k]["drive"] for k in choice["eligible_ids"]}=={"cubemars_ak10_9_v2_kv60"}
    assert choice["mass_regret_kg"] is None


def test_budget_witnesses_reproduce_and_optimum_ties():
    report=json.loads(study.ARCHIVE.read_bytes())["decisions"]
    for k in ("registered","lighter_mass"):
        assert report[k]["mass_regret_kg"]==0
        assert len(report[k]["minimum_mass_ties"])==2
    selected=report["lower_torque"]["chosen_evaluation_id"]
    assert report["lower_torque"]["evaluation"][selected]["marks"][0]["requested_torque_excess_nm"]==pytest.approx(3.5209525849577337-3.5)
    assert report["lower_stress"]["comparison"]=="no_feasible_alternative"
    assert report["twenty_percent_torque_reserve"]["chosen_evaluation_id"] is None


def test_censoring_preserves_nulls_and_limits_regret():
    data=json.loads(study.dataset.ARCHIVE.read_bytes())
    budget={"mass_kg":2,"requested_torque_nm":4,"stress_pa":100000}
    candidates=copy.deepcopy([e for e in data["episodes"] if e["role"]=="previously_observed_evaluation"])
    chosen=max(candidates,key=lambda e:e["inputs"]["mass_kg"])
    assert study.compare(candidates,chosen["id"],budget)["mass_regret_kg"]==pytest.approx(.110)
    unknown=next(e for e in candidates if e is not chosen)
    unknown["outputs"]["marks"][0]["peak_stress_pa"]=None
    result=study.compare(candidates,chosen["id"],budget)
    assert result["unknown_ids"]==[unknown["id"]] and result["mass_regret_kg"] is None
    assert result["evaluation"][unknown["id"]]["marks"][0]["stress_excess_pa"] is None
    blocked=next(e for e in data["episodes"] if e["inputs"]["task"]=="faceplate" and e["inputs"]["policy"]=="frozen")
    obs=study.evaluate(blocked,budget)
    assert obs["status"]=="ineligible" and obs["marks"][1]["requested_torque_excess_nm"] is None
