import copy
import pytest
from projects.manipulator import embodiment_micrometer_frozen_transfer as study


def test_choice_never_opens_fixture(monkeypatch):
    read = study.io.read
    refs = []
    def restricted(root,ref):
        assert ref in study.SOURCES and ref != study.chain.STRIP
        refs.append(ref)
        return read(root,ref)
    monkeypatch.setattr(study.io,"read",restricted)
    r = study.select()
    assert refs == list(study.SOURCES)
    assert [r["body"]["decisions"][k]["selected"] for k in ("registered","stress_90k","stress_91_5k","joint_reserve")] == ["3.59",None,"3.61","3.61"]


def test_frozen_choice_and_target_oracle():
    scores = study.audit()["scores"]
    assert scores["registered"]["mass_regret_kg"] == 0
    assert scores["stress_90k"]["target_feasible_after_abstention"] is True
    assert scores["stress_91_5k"]["mass_regret_kg"] == pytest.approx(.00165896)
    r = scores["joint_reserve"]
    assert r["frozen"] == "3.61" and r["target_only_oracle"] == "3.59" and r["status"] == "ineligible"
    assert r["target_witnesses"]["3.61"]["tasks"]["strip"]["margins"]["requested_nm"] == pytest.approx(-.000472376)


def test_missing_evidence_and_tamper():
    r = study.select()
    doc = study.io.read(study.io.choice.ROOT,study.chain.STRIP)
    stripped = copy.deepcopy(doc)
    stripped["rows"].pop()
    result = study.score(r,stripped)
    assert all(not s["oracle_complete"] and s["mass_regret_kg"] is None for s in result.values())
    assert result["joint_reserve"]["status"] == "unassessed"
    r["body"]["decisions"]["joint_reserve"]["selected"] = "3.59"
    with pytest.raises(ValueError,match="frozen"):
        study.score(r,doc)
