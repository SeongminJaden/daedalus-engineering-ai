import copy
import json
import pytest
from projects.manipulator import embodiment_spacer_budget_adapter as study


def test_regeneration_and_held_out_label_isolation():
    assert (json.dumps(study.audit(),sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()==study.ARCHIVE.read_bytes()
    source=study.load()
    first=study.fit(study.training_rows(source))
    for name in study.TEST:
        source["contexts"][name]={"caps":{"ignored":True},"choice":"arbitrary"}
    assert study.fit(study.training_rows(source))==first
    rows=study.training_rows(source)
    rows[0]["id"]=study.TEST[0]
    with pytest.raises(ValueError,match="split"):
        study.fit(rows)


def test_evidence_gate_and_violation_regret():
    d=json.loads(study.ARCHIVE.read_bytes())
    source=study.load()
    row=d["evaluation"]["stress_reserve/3.50s"]
    assert row["prediction"]["option"]=="3.9/16" and row["admission"]["option"] is None
    assert row["admission"]["verification"]["margins"]["stress_pa"]==pytest.approx(-533.818919)
    assert row["missed_feasible"] and row["oracle"]=="4.0/16" and row["mass_regret_kg"] is None
    key=row["prediction"]["option"]
    assert study.gate(row["prediction"],None,row["caps"],d["evidence_hashes"][key])["status"]=="unknown_evidence"
    altered=copy.deepcopy(source["options"][key])
    altered["phases"]["mark_1"]["metrics"]["stress_pa"]=1.
    with pytest.raises(ValueError,match="integrity"):
        study.gate(row["prediction"],altered,row["caps"],d["evidence_hashes"][key])


def test_ties_abstentions_and_no_extrapolation():
    d=json.loads(study.ARCHIVE.read_bytes())
    model=d["adapter"]
    assert all(study.predict(model,r["caps"])==r["prediction"] for r in d["evaluation"].values())
    assert sum(r["match"] for r in d["evaluation"].values())==3
    assert sum(r["admission"]["option"] is not None for r in d["evaluation"].values())==1
    caps=dict(d["evaluation"]["registered/3.75s"]["caps"],deadline_s=4.)
    assert study.predict(model,caps)["reason"]=="outside_training_range"
    model["model"]["rows"][0]["label"]="4.0/16"
    with pytest.raises(ValueError,match="Changed fitted"):
        study.predict(model,caps)
