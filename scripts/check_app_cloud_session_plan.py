"""Screen a proposed APP cloud session. This tool never launches resources."""
import argparse
from datetime import datetime
from decimal import Decimal, InvalidOperation, ROUND_CEILING
import json
from pathlib import Path

EVIDENCE = ("app_host_approved", "desktop_license_eligible", "gpu_driver_eligible",
            "cpu_ram_eligible", "quota_and_capacity_confirmed", "shutdown_verified",
            "residual_costs_quoted", "live_quote_verified")


def amount(value):
    if isinstance(value, bool) or value is None:
        raise ValueError("Missing numeric value")
    try:
        n = Decimal(str(value))
    except InvalidOperation as exc:
        raise ValueError("Invalid numeric value") from exc
    if not n.is_finite() or n < 0:
        raise ValueError("Expected finite nonnegative value")
    return n


def timestamp(value):
    t = datetime.fromisoformat(value)
    if t.tzinfo is None or t.utcoffset() is None:
        raise ValueError("Timezone required")
    return t


def quote_bounds(plan, estimate):
    """Check a declared live quote ceiling against the estimate and session budget."""
    try:
        quote = amount(plan.get("quote_max_usd"))
        budget = amount(plan.get("budget_usd"))
        if estimate is None:
            return None, ["quote_estimate_unknown"]
        cost = amount(estimate["total_with_tax_and_contingency_usd"])
    except (KeyError, TypeError, ValueError):
        return None, ["quote_limit_unverified"]
    blockers = []
    if quote < cost:
        blockers.append("quote_below_estimate")
    if quote > budget:
        blockers.append("quote_exceeds_session_budget")
    return quote, blockers


def screen(plan, now, max_minutes=120):
    """Return a planning estimate and blockers, never spending authorization."""
    if plan.get("schema") != "daedalus.app_cloud_session_plan.v1":
        raise ValueError("Unsupported plan schema")
    blockers = []
    evidence = plan.get("evidence", {})
    blockers.extend(f"unverified:{k}" for k in EVIDENCE if evidence.get(k) is not True)
    if plan.get("currency") != "USD":
        blockers.append("currency_not_usd")
    try:
        start, end = timestamp(plan["quote_valid_from"]), timestamp(plan["quote_valid_until"])
        if not start <= now < end:
            blockers.append("quote_not_current")
    except (KeyError, TypeError, ValueError):
        blockers.append("quote_time_unknown")
    estimate = None
    try:
        minutes = amount(plan.get("session_minutes"))
        shutdown = amount(plan.get("shutdown_minutes"))
        if minutes <= 0 or minutes > max_minutes:
            blockers.append("session_duration_outside_limit")
        if shutdown <= 0 or shutdown > minutes:
            blockers.append("shutdown_outside_session")
        # Budget for the full requested session even if shutdown is scheduled earlier.
        compute = amount(plan.get("vm_usd_per_hour")) * minutes / 60
        active = amount(plan.get("active_storage_usd_per_hour")) * minutes / 60
        residual = amount(plan.get("residual_storage_usd_per_hour")) * amount(plan.get("residual_storage_hours"))
        other = amount(plan.get("other_usd"))
        tax = amount(plan.get("tax_fraction"))
        reserve = amount(plan.get("contingency_fraction"))
        if tax > 1 or reserve > 1:
            blockers.append("invalid_tax_or_contingency")
        subtotal = compute + active + residual + other
        total = (subtotal * (1 + tax) * (1 + reserve)).quantize(Decimal(".01"), rounding=ROUND_CEILING)
        budget = amount(plan.get("budget_usd"))
        if total > budget:
            blockers.append("budget_exceeded")
        estimate = dict(compute_usd=str(compute), active_storage_usd=str(active),
                        residual_storage_usd=str(residual), other_usd=str(other),
                        total_with_tax_and_contingency_usd=str(total), budget_usd=str(budget))
    except (ValueError, ArithmeticError):
        blockers.append("cost_or_duration_unknown")
    return dict(schema="daedalus.app_cloud_session_screen.v1", estimate=estimate, blockers=blockers,
                status="blocked" if blockers else "ready_for_manual_review",
                spending_authorized=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path)
    parser.add_argument("--as-of", required=True, help="ISO 8601 timestamp with timezone")
    args = parser.parse_args()
    print(json.dumps(screen(json.loads(args.plan.read_text()), timestamp(args.as_of)), indent=2))
