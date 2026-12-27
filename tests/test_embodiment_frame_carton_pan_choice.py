import pytest
from projects.manipulator import embodiment_frame_carton_pan_choice as study


def test_deadlines_and_conditional_action_sharing():
    doc=study.report()
    strict,relaxed=doc["decisions"]
    assert strict["selected"] is None and relaxed["selected"]==["short","adapted"]
    rows={(r["design"],r["policy"]):r for r in relaxed["assessments"]}
    assert "pan_from_own_policy_prefix" in rows[("short","frozen")]["missing"]
    assert "mass" in rows[("nominal","adapted")]["rejected"]
    assert rows[("nominal","adapted")]["missing"]==["carton_dynamics","pan_dynamics"]
    assert len(set(doc["evidence"]["unique_chain_traces"]))==3
    assert all(not c["tracking"] for c in doc["evidence"]["failed_short_adapted_carton_controls"].values())


def test_missing_pan_cannot_select_or_infer_failure():
    evidence=study.load()
    for c in evidence["candidates"]:
        c["pan"]=None
    answer=study.decide(evidence,{"carton":1.25,"pan":1.})
    assert answer["selected"] is None and answer["disposition"]=="insufficient_evidence"
    with pytest.raises(ValueError,match="deadlines"):
        study.decide(evidence,{"carton":float("nan"),"pan":1})


def test_reject_tampered_archive(tmp_path):
    (tmp_path/study.PAN[0]).write_text("{}")
    with pytest.raises(ValueError,match="Changed source"):
        study.load(tmp_path)
