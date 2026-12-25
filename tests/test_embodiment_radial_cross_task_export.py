import copy
import hashlib

import pytest
from projects.manipulator import embodiment_radial_cross_task_export as study


@pytest.fixture(scope="module")
def document():
    return study.export()


def test_reproducible_roundtrip_and_pairing(document):
    raw = study.encode(document)
    assert study.coverage.choice.entry.SOURCE.with_name("embodiment-radial-cross-task-pairs-v1.json").read_bytes() == raw
    assert hashlib.sha256(raw).hexdigest() == "3fcc842f2fe9431778e0550f6ee569f310d9a3fd769b6c263c5d5b9777dbffa4"
    assert study.encode(study.read_verified(raw)) == raw
    inputs = {r["pair_id"]:r for r in document["inputs"]}
    assert len(inputs)==7 and len({r["task_id"] for r in inputs.values()})==5
    assert {r["pair_id"] for r in document["outcomes"]}==set(inputs)
    original = study.coverage.audit()
    for out in document["outcomes"]:
        row = inputs[out["pair_id"]]
        assert row["source_row"] == out["source_row"]
        assert row["family_split_group"] not in document["training"]["families"] and row["split"] == "held_out"
        reconstructed = dict(out["result"],task=row["task"],task_id=row["task_id"],
                             protocol=row["protocol"],evidence=out["evidence"])
        assert reconstructed == original["rows"][row["source_row"]]


def test_abstention_blocked_and_nulls(document):
    outcomes = [r["result"] for r in document["outcomes"]]
    absent = [r for r in outcomes if r["policy"]=="abstained"]
    assert len(absent)==3 and all(r["task_success"] is None and r["sampled_gate_pass"] is None for r in absent)
    failed, = [r for r in outcomes if r["policy"]=="issued_until_stop"]
    assert failed["site_status"]==["passed","passed","failed","blocked","blocked","blocked"]
    assert failed["task_success"] is False and failed["completion_s"] is None


@pytest.mark.parametrize("mutation",["duplicate","split","success","source","design","train_use"])
def test_refuses_modified_evidence(document,mutation):
    d = copy.deepcopy(document)
    if mutation=="duplicate":
        d["inputs"][1]=d["inputs"][0]
    elif mutation=="split":
        d["inputs"][0]["split"]="train"
    elif mutation=="success":
        next(r for r in d["outcomes"] if r["result"]["policy"]=="abstained")["result"]["task_success"]=True
    elif mutation=="source":
        d["outcomes"][0]["evidence_sha256"]={}
    elif mutation=="design":
        d["inputs"][0]["design_sha256"]=d["excluded_design_sha256"]
    else:
        d["usage"]="training"
    with pytest.raises(ValueError):
        study.read_verified(study.encode(d))


def test_refuses_duplicate_json_field(document):
    raw = study.encode(document).replace(b'"usage":',b'"usage":"training","usage":')
    with pytest.raises(ValueError,match="Duplicate JSON field"):
        study.read_verified(raw)
