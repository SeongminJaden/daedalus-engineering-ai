"""Screen a proposed set of APP cloud sessions without provisioning resources."""
import argparse
from datetime import timedelta
from decimal import Decimal
import json
from pathlib import Path

from scripts.check_app_cloud_session_plan import amount, screen, timestamp


def audit(schedule, now):
    if schedule.get("schema") != "daedalus.app_cloud_schedule.v1":
        raise ValueError("Unsupported schedule schema")
    budget = amount(schedule.get("budget_usd"))
    sessions = schedule.get("sessions")
    if not isinstance(sessions, list) or not sessions:
        raise ValueError("At least one session is required")
    blockers, rows, intervals, resources = [], [], [], set()
    ids = set()
    total = Decimal(0)
    complete = True
    for session in sessions:
        sid, storage = session["session_id"], session["storage_id"]
        if not isinstance(sid,str) or not sid or sid in ids:
            raise ValueError("Missing or duplicate session ID")
        if not isinstance(storage,str) or not storage or storage in resources:
            raise ValueError("Storage must be independently identified per session")
        ids.add(sid)
        resources.add(storage)
        start = timestamp(session["start_at"])
        plan = session["plan"]
        result = screen(plan, now)
        blockers.extend(f"{sid}:{b}" for b in result["blockers"])
        try:
            minutes = amount(plan.get("session_minutes"))
            # Whole minutes keep the interval and quoted duration unambiguous.
            if minutes != minutes.to_integral_value() or minutes <= 0 or minutes > 120:
                raise ValueError("Invalid duration")
            end = start + timedelta(minutes=int(minutes))
            intervals.append((start, end, sid))
            if start < now:
                blockers.append(f"{sid}:start_in_past")
            if timestamp(plan["quote_valid_until"]) < end or timestamp(plan["quote_valid_from"]) > start:
                blockers.append(f"{sid}:quote_does_not_cover_session")
        except (KeyError, ValueError, TypeError, OverflowError):
            blockers.append(f"{sid}:invalid_interval_or_quote")
        estimate = result["estimate"]
        cost = Decimal(estimate["total_with_tax_and_contingency_usd"]) if estimate else None
        if cost is None:
            complete = False
        else:
            total += cost
        rows.append(dict(session_id=sid, storage_id=storage, estimate_usd=str(cost) if cost is not None else None,
                         status=result["status"]))
    intervals.sort()
    for a,b in zip(intervals, intervals[1:]):
        if a[1] > b[0]:
            blockers.append(f"overlap:{a[2]}:{b[2]}")
    if not complete:
        blockers.append("total_cost_unknown")
    elif total > budget:
        blockers.append("schedule_budget_exceeded")
    return dict(schema="daedalus.app_cloud_schedule_screen.v1", sessions=rows,
                total_usd=str(total) if complete else None, budget_usd=str(budget), blockers=blockers,
                status="blocked" if blockers else "ready_for_manual_review", spending_authorized=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("schedule", type=Path)
    parser.add_argument("--as-of", required=True)
    args = parser.parse_args()
    print(json.dumps(audit(json.loads(args.schedule.read_text()), timestamp(args.as_of)), indent=2))
