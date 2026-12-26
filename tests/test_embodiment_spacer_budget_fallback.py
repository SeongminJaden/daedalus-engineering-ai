import copy
import json
import pytest
from projects.manipulator import embodiment_spacer_budget_fallback as study


def test_regeneration_and_post_decision_oracle():
    encoded=json.dumps(study.audit(),sort_keys=True,separators=(",",":"),allow_nan=False)+"\n"
    assert encoded.encode()==study.ARCHIVE.read_bytes()
    d=json.loads(encoded)
    checks=d["verification_counts"]
    assert checks==dict(original=2,fallback_additional=10,combined=12,exhaustive=16)
    assert all(r["supervisor"]["matches_oracle"] for r in d["post_decision_comparison"].values())
    assert d["post_decision_comparison"]["stress_reserve/3.50s"]["original"]["missed_feasible"]


def test_supervisor_uses_only_single_option_checks_and_frozen_model(monkeypatch):
    prior,source=study.load_inputs()
    request="stress_reserve/3.50s"
    del source["contexts"]
    del prior["evaluation"]
    monkeypatch.setattr(study.frozen,"fit",lambda *_:pytest.fail("Refit during decision"))
    old=study.frozen.selector.decide
    seen=[]
    def single(options,caps):
        assert len(options)==1
        seen.append(next(iter(options)))
        return old(options,caps)
    monkeypatch.setattr(study.frozen.selector,"decide",single)
    result=study.route(prior["adapter"],study.REQUESTS[request],study.frozen.selector.ROSTER,source["options"],prior["evidence_hashes"])
    assert seen==["3.9/16","3.9/20","4.0/16"]
    assert result["option"]=="4.0/16" and result["original_option"] is None
    assert [c["verification"]["failed"] for c in result["checks"]]==[["stress_pa"],["deadline_s"],[]]


def test_unknown_is_distinct_from_rejection_and_corruption():
    prior,source=study.load_inputs()
    options=copy.deepcopy(source["options"])
    del options["4.0/16"]
    args=(prior["adapter"],study.REQUESTS["stress_reserve/3.50s"],study.frozen.selector.ROSTER)
    result=study.route(*args,options,prior["evidence_hashes"])
    assert result["status"]=="unknown" and result["option"] is None
    assert result["unknown"]==["4.0/16"] and result["total_checks"]==4
    options["3.9/16"]["mass_kg"]+=1
    with pytest.raises(ValueError,match="integrity"):
        study.route(*args,options,prior["evidence_hashes"])
