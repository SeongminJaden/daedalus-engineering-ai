import copy

import pytest

from scripts.reconcile_app_credit_receipt import reconcile


def sample():
    return dict(schema="daedalus.app_credit_receipt.v1",run_id="synthetic-run",
                balance_basis="posted_excluding_holds",all_account_movements_included=True,
                app_track_verified=True,posted_before=200,posted_after=197,quoted_max=5,
                app_allocation=100,prior_app_spent=10,other_app_pending=2,
                transactions=[dict(id="a",status="settled",track="app",run_id="synthetic-run",credits=3),
                              dict(id="b",status="pending",track="app",run_id="synthetic-run",credits=2)])


def test_pending_counted_once_and_no_authorization():
    r = reconcile(sample())
    assert r["status"]=="reconciled" and r["remaining_after_commitments"]=="83"
    assert r["app_settled"]=="3" and r["app_pending"]=="2"
    assert not r["spending_authorized"] and not r["ledger_modified"]


def test_mismatch_unknown_basis_and_budget_block():
    p = sample()
    p.update(posted_after=196,balance_basis="available",app_allocation=14)
    r = reconcile(p)
    assert {"posted_balance_mismatch","unknown_balance_basis","app_allocation_exceeded"} <= set(r["blockers"])
    assert r["status"]=="review_required"


def test_duplicate_and_wrong_run_rejected():
    p = sample()
    p["transactions"].append(copy.deepcopy(p["transactions"][0]))
    with pytest.raises(ValueError,match="duplicate"):
        reconcile(p)
    p = sample()
    p["transactions"][0]["run_id"]="other"
    with pytest.raises(ValueError,match="Unmatched"):
        reconcile(p)


def test_no_charge_evidence_does_not_imply_free():
    p = sample()
    p.update(transactions=[],posted_after=p["posted_before"])
    assert "app_charge_evidence_missing" in reconcile(p)["blockers"]
    p["zero_cost_verified"] = True
    assert reconcile(p)["status"] == "reconciled"


def test_allocation_cannot_be_increased_by_receipt():
    p = sample()
    p["app_allocation"] = 200
    assert "app_allocation_policy_mismatch" in reconcile(p)["blockers"]
