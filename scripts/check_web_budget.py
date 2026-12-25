"""Screen a manually verified WEB quote against a shared credit pool. Never spends."""
import argparse
from datetime import datetime, timedelta
from decimal import Decimal, InvalidOperation
import hashlib
import json
from pathlib import Path
import re
from zoneinfo import ZoneInfo

KST = ZoneInfo("Asia/Seoul")
APP_ALLOCATION = Decimal(100)
WEB_CRITICAL_RESERVE = Decimal(60)
WEB_ROUTINE_DAILY_CAP = Decimal(6)


def settings_fingerprint(settings):
    """Hash the complete locally recorded settings, including individual options."""
    if not isinstance(settings, dict) or not settings:
        raise ValueError("Expected nonempty settings object")
    raw = json.dumps(settings, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def amount(value):
    if value is None or isinstance(value, bool):
        raise ValueError("Unknown credit amount")
    try:
        n = Decimal(str(value))
    except InvalidOperation as exc:
        raise ValueError("Invalid credit amount") from exc
    if not n.is_finite() or n < 0:
        raise ValueError("Expected finite nonnegative credits")
    return n


def timestamp(value):
    try:
        t = datetime.fromisoformat(value)
    except (TypeError, ValueError) as exc:
        raise ValueError("Expected timezone-aware timestamp") from exc
    if t.utcoffset() is None:
        raise ValueError("Expected timezone-aware timestamp")
    return t


def screen(record, as_of, max_age_seconds=300):
    """All inputs are declarations. Pending transactions exclude posted debits."""
    now = timestamp(as_of)
    if type(max_age_seconds) is not int or max_age_seconds <= 0:
        raise ValueError("Expected positive freshness window")
    blockers = []
    for key in ("balance_verified", "quote_verified", "commitments_complete"):
        if record.get(key) is not True:
            blockers.append(key)
    for key in ("balance_at", "quote_at"):
        at = timestamp(record.get(key))
        if not timedelta(0) <= now-at <= timedelta(seconds=max_age_seconds):
            blockers.append("stale_or_future_" + key)
    if record.get("balance_basis") != "posted_excluding_holds":
        blockers.append("unknown_balance_basis")
    run = record.get("run_id")
    if not isinstance(run,str) or not run.strip():
        blockers.append("missing_run_id")
    if record.get("quote_run_id") != run or not run:
        blockers.append("quote_run_mismatch")
    for field in ("input_sha256", "settings_sha256"):
        expected = record.get(field)
        quoted = record.get("quote_" + field)
        if not isinstance(expected, str) or not re.fullmatch(r"[0-9a-f]{64}", expected):
            blockers.append("invalid_" + field)
        if quoted != expected or expected is None:
            blockers.append("quote_" + field + "_mismatch")
    mode = record.get("mode")
    if mode not in ("routine","critical"):
        raise ValueError("Unknown WEB category")
    balance = amount(record.get("posted_balance"))
    quote = amount(record.get("quoted_max"))
    allocation = amount(record.get("app_allocation"))
    spent = amount(record.get("app_settled_total"))
    reserve = amount(record.get("web_critical_reserve"))
    cap = amount(record.get("routine_daily_cap"))
    if allocation != APP_ALLOCATION:
        blockers.append("app_allocation_policy_mismatch")
    if reserve < WEB_CRITICAL_RESERVE:
        blockers.append("critical_reserve_below_policy")
    if cap > WEB_ROUTINE_DAILY_CAP:
        blockers.append("routine_cap_above_policy")
    entries = record.get("transactions")
    if not isinstance(entries,list):
        raise ValueError("Complete transaction list required")
    seen, pending, app_pending, routine_today = set(), Decimal(0), Decimal(0), Decimal(0)
    day = now.astimezone(KST).date()
    for entry in entries:
        ident, state, track = entry.get("id"), entry.get("status"), entry.get("track")
        if not isinstance(ident,str) or not ident or ident in seen:
            raise ValueError("Missing or duplicate transaction ID")
        seen.add(ident)
        if entry.get("run_id") == run and state in ("pending", "settled"):
            blockers.append("run_already_committed")
        if state not in ("settled","pending","void") or track not in ("app","routine","critical"):
            raise ValueError("Unknown transaction state or track")
        value = amount(entry.get("credits"))
        at = timestamp(entry.get("at"))
        if at > now:
            raise ValueError("Future transaction")
        if state == "pending":
            pending += value
            if track == "app":
                app_pending += value
        if track == "routine" and (state == "pending" or
                state == "settled" and at.astimezone(KST).date() == day):
            routine_today += value
    if spent + app_pending > allocation:
        blockers.append("app_allocation_exceeded")
    app_remaining = max(Decimal(0), allocation-spent-app_pending)
    available = max(Decimal(0), balance-pending-app_remaining)
    if quote > available:
        blockers.append("insufficient_web_funds")
    if mode == "routine":
        if available-quote < reserve:
            blockers.append("critical_reserve_protected")
        if routine_today+quote > cap:
            blockers.append("routine_daily_cap")
    return dict(schema="daedalus.web_budget_screen.v1",
                status="review_required" if blockers else "within_declared_limits",
                blockers=blockers, web_available=str(available), app_uncommitted_reserve=str(app_remaining),
                pending_total=str(pending), routine_daily_committed=str(routine_today),
                spending_authorized=False, ledger_modified=False)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("record", type=Path, help="Private local declarations")
    p.add_argument("--as-of", required=True)
    args = p.parse_args()
    print(json.dumps(screen(json.loads(args.record.read_text()), args.as_of), indent=2))
