import json
import pytest
from projects.manipulator import embodiment_development_strength_basis as model


def test_property_provenance_and_missing_candidate_allowable():
    path=model.replay.model.DATA/"embodiment-development-strength-basis-v1.json"
    doc=json.loads(path.read_text())
    assert doc.pop("content_sha256")==model.study()["content_sha256"]==model.replay.model._digest(doc)
    assert sorted(r["yield_pa"] for r in doc["references"].values())==[230e6,263e6,270e6,283e6]
    assert len(doc["rows"])==9
    for r in doc["rows"]:
        assert r["design_allowable_pa"] is None and r["design_factor_of_safety"] is None
        assert r["unassessed_ticks"]==[0,27] and r["assessed_interior_ticks"]==26
        for key,ratio in r["coupon_yield_to_peak_normal_demand"].items():
            ref=doc["references"][key]
            assert ref["document_url"] and ref["machine"] and ref["standard"]
            assert ratio*r["peak_absolute_root_normal_stress_pa"] == pytest.approx(ref["yield_pa"])
