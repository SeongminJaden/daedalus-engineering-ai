import copy
import json
import pytest
from projects.manipulator import embodiment_radial_two_origin_choice as study


def test_byte_repro_and_coverage():
    report = study.audit()
    assert (json.dumps(report,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()==study.ARCHIVE.read_bytes()
    assert report["decision"]==dict(eligible=["short"],frontier=["short"],selected="short")
    missing, failed = report["candidates"]["nominal"]["origins"]
    assert missing["status"]=="unassessed" and missing["passed_goals"] is None
    assert [s["status"] for s in failed["sites"]]==["passed","failed","blocked"]
    assert report["candidates"]["nominal"]["costs"]["worst_completion_s"] is None


def test_independent_maxima_and_nondominance():
    candidates=study.audit()["candidates"]
    for case in candidates.values():
        seen=[m for o in case["origins"] for m in o["measurements"]]
        assert max(m["requested_nm"] for m in seen)==case["costs"]["worst_requested_nm"]
        assert max(m["stress_pa"] for m in seen)==case["costs"]["worst_stress_pa"]
    model=copy.deepcopy(candidates["short"])
    heavier=copy.deepcopy(model)
    heavier["costs"]["forearm_mass_kg"]+=.1
    assert study.choice.decide({"a":model,"b":heavier})["frontier"]==["a"]
    heavier["costs"]["worst_stress_pa"]-=1
    assert study.choice.decide({"a":model,"b":heavier})["frontier"]==["a","b"]


def test_wrong_model_refused(monkeypatch):
    pin=study.pair.radial.previous.pinned
    def changed(path, sha):
        result=pin(path,sha)
        if path==study.first.ARCHIVE:
            result["radial"][0]["request"]["model_sha256"]="different"
        return result
    monkeypatch.setattr(study.pair.radial.previous,"pinned",changed)
    with pytest.raises(ValueError,match="policy mismatch"):
        study.audit()
