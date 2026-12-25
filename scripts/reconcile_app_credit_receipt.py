"""Reconcile a locally supplied APP receipt without modifying the private budget ledger."""
import argparse
from decimal import Decimal, InvalidOperation
import json
from pathlib import Path

from scripts.check_web_budget import APP_ALLOCATION


def credit(value):
    if isinstance(value,bool) or value is None:
        raise ValueError("Unknown credit amount")
    try:
        value = Decimal(str(value))
    except InvalidOperation as exc:
        raise ValueError("Invalid credit amount") from exc
    if not value.is_finite() or value < 0:
        raise ValueError("Expected nonnegative finite credits")
    return value


def reconcile(receipt):
    """Require posted balances and complete, unique transaction evidence."""
    if receipt.get("schema") != "daedalus.app_credit_receipt.v1":
        raise ValueError("Unsupported receipt schema")
    blockers = []
    if receipt.get("balance_basis") != "posted_excluding_holds":
        blockers.append("unknown_balance_basis")
    if receipt.get("all_account_movements_included") is not True:
        blockers.append("incomplete_account_movements")
    if receipt.get("app_track_verified") is not True:
        blockers.append("app_track_unverified")
    if not receipt.get("run_id"):
        blockers.append("missing_run_id")
    seen = set()
    app_entries = 0
    settled = pending = other = Decimal(0)
    entries = receipt.get("transactions")
    if not isinstance(entries, list):
        raise ValueError("Transaction list required")
    for entry in entries:
        ident, state, track = entry.get("id"),entry.get("status"),entry.get("track")
        if not isinstance(ident,str) or not ident or ident in seen:
            raise ValueError("Missing or duplicate transaction ID")
        seen.add(ident)
        amount = credit(entry.get("credits"))
        if state not in ("settled","pending","void") or track not in ("app","other"):
            raise ValueError("Unknown transaction status or track")
        if track=="app" and entry.get("run_id")!=receipt.get("run_id"):
            raise ValueError("Unmatched APP run")
        if track=="app" and state in ("settled","pending"):
            app_entries += 1
        if state=="settled":
            if track=="app":
                settled += amount
            else:
                other += amount
        elif state=="pending" and track=="app":
            pending += amount
    if not app_entries and receipt.get("zero_cost_verified") is not True:
        blockers.append("app_charge_evidence_missing")
    before, after = credit(receipt.get("posted_before")), credit(receipt.get("posted_after"))
    if before-after != settled+other:
        blockers.append("posted_balance_mismatch")
    quote = credit(receipt.get("quoted_max"))
    if settled+pending > quote:
        blockers.append("quote_exceeded")
    allocation = credit(receipt.get("app_allocation"))
    if allocation != APP_ALLOCATION:
        blockers.append("app_allocation_policy_mismatch")
    prior = credit(receipt.get("prior_app_spent"))
    other_pending = credit(receipt.get("other_app_pending"))
    remaining = allocation-prior-other_pending-settled-pending
    if remaining < 0:
        blockers.append("app_allocation_exceeded")
    return dict(schema="daedalus.app_credit_reconciliation.v1",status="review_required" if blockers else "reconciled",
                blockers=blockers,app_settled=str(settled),app_pending=str(pending),
                remaining_after_commitments=str(remaining),spending_authorized=False,
                ledger_modified=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("receipt",type=Path,help="Private local receipt JSON")
    args = parser.parse_args()
    print(json.dumps(reconcile(json.loads(args.receipt.read_text())),indent=2))
