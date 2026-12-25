"""Reconcile declared APP cloud receipts against a bounded local session schedule."""
import argparse
from datetime import timedelta
from decimal import Decimal
import json
from pathlib import Path

from scripts.check_app_cloud_session_plan import amount, screen, timestamp
from scripts.check_app_session_receipt import review as review_receipt


def reconcile(schedule, receipts):
    if schedule.get("schema") != "daedalus.app_cloud_schedule.v1" or not isinstance(receipts, list):
        raise ValueError("Expected schedule and receipt list")
    budget = amount(schedule.get("budget_usd"))
    sessions = schedule.get("sessions")
    if not isinstance(sessions, list) or not sessions:
        raise ValueError("Expected planned sessions")
    plans, intervals, storage_ids = {}, [], set()
    blockers = []
    planned_total = Decimal(0)
    for session in sessions:
        sid, storage = session.get("session_id"), session.get("storage_id")
        if (not isinstance(sid, str) or not sid or sid in plans
                or not isinstance(storage, str) or not storage or storage in storage_ids):
            raise ValueError("Missing or duplicate session or storage identity")
        storage_ids.add(storage)
        start = timestamp(session["start_at"])
        plan = session["plan"]
        minutes = amount(plan.get("session_minutes"))
        if minutes != minutes.to_integral_value() or not 0 < minutes <= 120:
            raise ValueError("Invalid planned session duration")
        end = start + timedelta(minutes=int(minutes))
        intervals.append((start, end, sid))
        result = screen(plan, start)
        blockers.extend(f"{sid}:plan:{b}" for b in result["blockers"])
        if timestamp(plan["quote_valid_until"]) < end:
            blockers.append(f"{sid}:quote_does_not_cover_session")
        if result["estimate"] is None:
            raise ValueError("Unknown planned cost")
        ceiling = Decimal(result["estimate"]["total_with_tax_and_contingency_usd"])
        planned_total += ceiling
        if (not session.get("host_id") or plan.get("quote_host_id") != session["host_id"]
                or plan.get("quote_storage_id") != storage
                or not plan.get("quote_reference")):
            blockers.append(f"{sid}:plan_binding_unverified")
        plans[sid] = (session, start, end, ceiling)
    if planned_total > budget:
        blockers.append("planned_budget_exceeded")
    intervals.sort()
    for a, b in zip(intervals, intervals[1:]):
        if a[1] > b[0]:
            blockers.append(f"overlap:{a[2]}:{b[2]}")

    seen_sessions, runs, charges = set(), set(), set()
    posted = pending = Decimal(0)
    rows = []
    for receipt in receipts:
        sid = receipt.get("session_id")
        run = receipt.get("run_id")
        if sid not in plans or sid in seen_sessions or not isinstance(run, str) or not run or run in runs:
            raise ValueError("Unknown or duplicate session or run")
        seen_sessions.add(sid)
        runs.add(run)
        session, start, end, ceiling = plans[sid]
        result = review_receipt(receipt)
        blockers.extend(f"{sid}:{b}" for b in result["blockers"])
        if (receipt.get("host_id") != session.get("host_id")
                or receipt.get("storage_id") != session["storage_id"]
                or receipt.get("quote_reference") != session["plan"].get("quote_reference")):
            blockers.append(f"{sid}:receipt_binding_mismatch")
        if not (start <= timestamp(receipt["started_at"])
                <= timestamp(receipt["shutdown_deadline"]) <= end):
            blockers.append(f"{sid}:outside_planned_window")
        if timestamp(receipt["shutdown_deadline"]) > timestamp(receipt["started_at"]) + timedelta(
                minutes=float(amount(session["plan"]["shutdown_minutes"]))):
            blockers.append(f"{sid}:shutdown_exceeds_plan")
        if amount(receipt.get("quoted_max_usd")) > ceiling:
            blockers.append(f"{sid}:quote_exceeds_planned_ceiling")
        if session["storage_id"] not in {r["id"] for r in receipt["residual_resources"]}:
            blockers.append(f"{sid}:storage_cleanup_missing")
        for charge in receipt["charges"]:
            if charge["id"] in charges:
                raise ValueError("Charge appears in multiple sessions")
            charges.add(charge["id"])
        posted += Decimal(result["posted_usd"])
        pending += Decimal(result["pending_usd"])
        rows.append(dict(session_id=sid, run_id=run, status=result["status"]))
    for sid in sorted(plans.keys() - seen_sessions):
        blockers.append(f"{sid}:receipt_missing")
    if posted + pending > budget:
        blockers.append("schedule_budget_exceeded")
    return dict(schema="daedalus.app_cloud_reconciliation.v1",
                status="review_required" if blockers else "declared_reconciled",
                blockers=blockers, posted_usd=str(posted), pending_usd=str(pending),
                budget_usd=str(budget), planned_usd=str(planned_total), sessions=rows, resource_actions_taken=False,
                evidence_authenticity_verified=False, spending_authorized=False)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("schedule", type=Path)
    p.add_argument("receipts", type=Path)
    args = p.parse_args()
    print(json.dumps(reconcile(json.loads(args.schedule.read_text()),
                               json.loads(args.receipts.read_text())), indent=2))
