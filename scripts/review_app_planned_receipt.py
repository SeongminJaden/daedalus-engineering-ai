"""Bind a declared closed cloud receipt to its previously reviewed session plan."""
import argparse
from datetime import timedelta
import json
from pathlib import Path

from scripts.check_app_cloud_schedule import audit as schedule_audit
from scripts.check_app_cloud_session_plan import amount, timestamp
from scripts.check_app_session_receipt import review as receipt_review
from scripts.review_app_cloud_bundle import review as bundle_review


def review(bundle, session_id, receipt, plan_as_of):
    plan_check = bundle_review(bundle, plan_as_of)
    blockers = list(plan_check["blockers"])
    sessions = [s for s in bundle["schedule"]["sessions"] if s["session_id"] == session_id]
    if len(sessions) != 1:
        raise ValueError("Unknown or ambiguous planned session")
    session = sessions[0]
    plan = session["plan"]
    host = next((h for h in bundle["hosts"] if h["host_id"] == session.get("host_id")), None)
    closed = receipt_review(receipt)
    blockers.extend(closed["blockers"])
    for field, expected in (("session_id", session_id), ("host_id", session.get("host_id")),
                            ("storage_id", session["storage_id"]), ("quote_reference", plan.get("quote_reference")),
                            ("provider", host.get("provider") if host else None)):
        if not expected or receipt.get(field) != expected:
            blockers.append("binding_mismatch:" + field)
    start = timestamp(session["start_at"])
    deadline = start + timedelta(minutes=float(amount(plan["shutdown_minutes"])))
    actual_start = timestamp(receipt["started_at"])
    actual_deadline = timestamp(receipt["shutdown_deadline"])
    if not start <= actual_start < actual_deadline <= deadline:
        blockers.append("outside_planned_shutdown_window")
    try:
        quote = amount(plan.get("quote_max_usd"))
        estimate, = [s for s in schedule_audit(bundle["schedule"], timestamp(plan_as_of))["sessions"]
                     if s["session_id"] == session_id]
        if (amount(receipt.get("quoted_max_usd")) != quote or estimate["estimate_usd"] is None
                or amount(estimate["estimate_usd"]) > quote or quote > amount(plan["budget_usd"])):
            blockers.append("quote_limit_mismatch")
    except (TypeError, ValueError, KeyError):
        blockers.append("quote_limit_unverified")
    if session["storage_id"] not in {r.get("id") for r in receipt["residual_resources"]}:
        blockers.append("planned_storage_not_in_inventory")
    return dict(schema="daedalus.app_planned_receipt_review.v1", session_id=session_id,
                status="review_required" if blockers else "declared_closed",
                blockers=blockers, spending_authorized=False, evidence_authenticity_verified=False,
                scope="Declared plan and receipt bindings only. No cloud resources are inspected or changed.")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("bundle", type=Path)
    p.add_argument("session_id")
    p.add_argument("receipt", type=Path)
    p.add_argument("--plan-as-of", required=True)
    args = p.parse_args()
    print(json.dumps(review(json.loads(args.bundle.read_text()), args.session_id,
                            json.loads(args.receipt.read_text()), args.plan_as_of), indent=2))
