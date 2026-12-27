import pytest
from projects.manipulator import embodiment_four_cell_choice as study


def sources():
    return [study.split.io.read(study.split.io.choice.ROOT,r) for r in (study.contrasts.MATCHED,study.BRIDGE,study.CONTROL)]


def test_robust_vs_frozen_choices_and_physical_witnesses(monkeypatch):
    events=[]
    read,seal = study.split.io.read,study.split.seal
    def record_read(root,ref):
        events.append(ref[0])
        return read(root,ref)
    def record_seal(dev,caps):
        events.append("seal")
        return seal(dev,caps)
    monkeypatch.setattr(study.split.io,"read",record_read)
    monkeypatch.setattr(study.split,"seal",record_seal)
    report=study.audit()
    assert events == [study.contrasts.MATCHED[0],"seal","seal","seal",study.BRIDGE[0],study.CONTROL[0]]
    scenarios=report["scenarios"]
    assert [scenarios[n]["four_cell_decision"]["selected"] for n in study.CONTEXTS] == ["3.60","3.66",None]
    assert scenarios["registered"]["four_cell_decision"]["feasible"] == ["3.60","3.66"]
    c=scenarios["combined_reserve"]
    assert c["indicator_receipt"]["body"]["selected"]=="3.66"
    assert set(c["remaining_cell_scores"])==set(study.CELLS[1:])
    assert c["remaining_cell_scores"]["yaw_indicator"]["status"]=="eligible"
    for reset in ("original","yaw"):
        assert c["remaining_cell_scores"][reset+"_relay"]["margins"]["requested_nm"] < -0.0088
        lighter=c["four_cell_decision"]["designs"]["3.60"]["cells"][reset+"_indicator"]
        assert lighter["margins"]["stress_pa"] < -95
    assert report["full_batch_duty"] is None


def test_censoring_and_known_failure():
    matched,b,c=sources()
    arms=study.assemble(matched["comparison"]["development"],b,c)
    del arms["3.66"]["cells"]["yaw_relay"]
    result=study.assess(arms,study.CONTEXTS["stress_reserve"])
    assert result["selected"] is None and result["designs"]["3.66"]["status"]=="unknown"
    combined=study.assess(arms,study.CONTEXTS["combined_reserve"])
    assert combined["designs"]["3.66"]["status"]=="ineligible"
    assert combined["designs"]["3.66"]["cells"]["yaw_relay"]["status"]=="unknown"


def test_reject_duplicate_trace_and_invalid_caps():
    matched,b,c=sources()
    dev=matched["comparison"]["development"]
    arms=study.assemble(dev,b,c)
    with pytest.raises(ValueError,match="constraint"):
        study.assess(arms,dict(study.split.BASE,task_s=float("nan")))
    b["rows"]["3.66"]["yaw_indicator"]["trace_sha256"]=b["rows"]["3.60"]["yaw_indicator"]["trace_sha256"]
    with pytest.raises(ValueError,match="Duplicate"):
        study.assemble(dev,b,c)
