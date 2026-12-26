from copy import deepcopy
import pytest
from projects.manipulator import embodiment_equivariant_wall_choice as study


def test_paired_frozen_commands_and_screen():
    d=study.audit()
    b=d["decision"]["body"]
    assert b["choice"]=="4.1" and d["decision"]["sha256"]==study.prior.digest(b)
    small,large=(b["scores"][w] for w in ("4.0","4.1"))
    for result in (small,large):
        assert result["status"]=="exact_trace_match" and len(result["witnesses"])==2
        assert all(w["identical_command"] and w["reusable_trace_sha256"] for w in result["witnesses"])
    assert small["score"]["failures"]==["stress_pa"]
    assert large["score"]["margins"]["stress_pa"]==pytest.approx(259.1949192884)
    assert large["score"]["values"]["elapsed_s"]==3.5


def test_abstention_never_reuses_metrics_and_transfer_exclusions_retained():
    d=study.audit()
    for r in d["spacer_parity"].values():
        assert r["status"]=="abstained" and r["score"] is None
        assert r["witnesses"][0]["reusable_trace_sha256"] is None
    e=d["evaluation"]
    assert e["chosen_status"]=="unknown" and e["cases"]["4.0"] is None
    assert [l["status"] for l in e["cases"]["4.1"]["legs"]]==["passed","excluded"]
    assert e["cases"]["4.1"]["legs"][1]["trace_sha256"] is None


def test_no_transfer_row_in_selection_and_tampering_refused():
    dataset=study.prior.inputs(study.prior.DATA_PATH)
    with pytest.raises(ValueError,match="roster"):
        study.freeze([r for r in dataset["episodes"] if r["fixture"]=="shim_carrier"],{},{},{},[])
    receipt=deepcopy(study.audit()["decision"])
    receipt["body"]["choice"]="4.0"
    reed=study.policy.old.pinned(study.DIRECTORY/"embodiment-reed-switch-transfer-v1.json",study.REED_SHA)
    with pytest.raises(ValueError,match="mismatch"):
        study.transfer(receipt,reed)
