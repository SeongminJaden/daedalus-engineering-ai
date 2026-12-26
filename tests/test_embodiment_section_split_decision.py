import json
from copy import deepcopy
import pytest
from projects.manipulator import embodiment_section_split_decision as study


def test_byte_exact_and_recorded_outcomes():
    data=study.audit()
    assert study.encoded(data).encode()==study.ARCHIVE.read_bytes()
    assert {k:r["body"]["chosen_wall"] for k,r in data["decisions"].items()}=={
        "registered":"4.1","light_mass":"4.0","torque_reserve":None}
    m,s=(data["evaluations"][k] for k in ("manifold","shim_carrier"))
    assert m["registered"]["chosen_status"]==s["registered"]["chosen_status"]=="feasible"
    assert m["registered"]["stress_regret_pa"]==0
    assert s["registered"]["stress_regret_pa"] is None
    assert m["light_mass"]["chosen_status"]=="ineligible"
    assert m["light_mass"]["scores"]["4.0"]["margins"]["stress_pa"]==pytest.approx(-1361.246152)
    assert s["light_mass"]["chosen_status"]=="unknown"
    assert s["torque_reserve"]["chosen_status"]=="abstained"
    assert s["torque_reserve"]["best_observed_wall"]=="4.1"


def test_changed_evaluation_outcomes_cannot_change_selection(monkeypatch):
    original=study.inputs(study.DATA_PATH)
    fixed=study.audit()["decisions"]
    changed=deepcopy(original)
    for row in changed["episodes"]:
        if row["role"]!="design_selection" and row["outcome"]:
            row["outcome"]["observed_peaks"]["stress_pa"]=1.e9
    monkeypatch.setattr(study,"inputs",lambda path:changed)
    result=study.audit()
    assert result["decisions"]==fixed
    assert result["evaluations"]["shim_carrier"]["registered"]["chosen_status"]=="ineligible"
    with pytest.raises(ValueError,match="mixed"):
        study.freeze([r for r in changed["episodes"] if r["fixture"]=="shim_carrier"],changed["designs"],study.BASE)


def test_inclusive_bounds_and_provenance(tmp_path):
    data=study.inputs(study.DATA_PATH)
    row=data["episodes"][0]
    design=data["designs"][row["wall_mm"]]
    caps=study.assess(row,design,study.BASE)["values"]
    exact=study.assess(row,design,caps)
    assert exact["status"]=="feasible" and set(exact["margins"].values())=={0.}
    for key in caps:
        tighter=dict(caps)
        tighter[key]-=1.e-6
        assert study.assess(row,design,tighter)["failures"]==[key]
    path=tmp_path/"modified.json"
    path.write_text(json.dumps(data))
    with pytest.raises(ValueError,match="digest"):
        study.inputs(path)
