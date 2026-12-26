from copy import deepcopy
import json

import pytest
from projects.manipulator import embodiment_indicator_tolerance_dataset as study


def test_roundtrip_and_grouped_coverage():
    d=study.export(2.,"nominal_lower",study.choice.CAPS)
    wire=study.choice.encoded(d)
    assert study.validate(json.loads(wire))
    assert wire==study.choice.encoded(study.export(2.,"nominal_lower",study.choice.CAPS))
    assert len({r["id"] for r in d["rows"]})==6
    assert {r["design_input"]["task_group"] for r in d["rows"]}=={d["group_id"]}
    observed=[r for r in d["rows"] if r["status"]=="observed"]
    assert len(observed)==3
    assert len({r["outcome"]["trace_sha256"][-1] for r in observed})==3
    assert all(r["outcome"]["baseline_request"]=="abstained" and r["outcome"]["adapted_request"]=="issued" for r in observed)
    assert d["registered_decision_sha256"]==d["decision_sha256"]
    assert d["decision"]["selected"]=="3.60"
    assert study.replay(d["rows"],1.5,"nominal",study.choice.CAPS)["selected"]=="3.66"
    assert study.replay(d["rows"],2.,"nominal_both",study.choice.CAPS)["selected"] is None


def test_resealed_fabrications_and_leakage_refused():
    original=study.export(2.,"nominal_lower",study.choice.CAPS)
    for field in ("invent","split","source"):
        d=deepcopy(original)
        observed,missing=d["rows"][0],d["rows"][2]
        if field=="invent":
            missing.update(status="observed",outcome=observed["outcome"],execution_source=observed["execution_source"])
        elif field=="split":
            observed["split"]="train"
        else:
            observed["execution_source"]["sha256"]="0"*64
        d["rows_sha256"]=study.choice.digest(d["rows"])
        with pytest.raises(ValueError):
            study.validate(d)
    with pytest.raises(ValueError,match="Duplicate"):
        study.replay(original["rows"]+[original["rows"][0]],2.,"nominal",study.choice.CAPS)


def test_cap_changes_do_not_duplicate_evidence():
    d=study.export(2.,"nominal_lower",dict(study.choice.CAPS,stress_pa=91950.))
    base=study.export(2.,"nominal_lower",study.choice.CAPS)
    assert d["rows_sha256"]==base["rows_sha256"] and d["group_id"]==base["group_id"]
    assert d["decision_sha256"]!=base["decision_sha256"]
    assert d["decision"]["selected"] is None
