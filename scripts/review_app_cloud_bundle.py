"""Bind planned APP sessions to host-specific evidence and quotes for manual review."""
import argparse
from datetime import timedelta
from decimal import Decimal
import json
from pathlib import Path

from scripts.check_app_cloud_schedule import audit as schedule_audit
from scripts.check_app_cloud_session_plan import amount, quote_bounds, timestamp
from scripts.check_app_host_evidence import required_evidence, screen as host_screen


def review(bundle, as_of):
    if bundle.get("schema") != "daedalus.app_cloud_bundle.v1":
        raise ValueError("Unsupported bundle")
    now = timestamp(as_of)
    schedule = bundle["schedule"]
    result = schedule_audit(schedule, now)
    blockers = list(result["blockers"])
    hosts = {}
    estimates = {row["session_id"]: row["estimate_usd"] for row in result["sessions"]}
    quote_total = Decimal(0)
    quotes_complete = True
    for host in bundle["hosts"]:
        ident = host.get("host_id")
        if not isinstance(ident, str) or not ident.strip() or ident in hosts:
            raise ValueError("Missing or duplicate host identity")
        hosts[ident] = host
    for session in schedule["sessions"]:
        sid, plan = session["session_id"], session["plan"]
        estimate = estimates[sid]
        quote, quote_blockers = quote_bounds(plan, None if estimate is None else
                                             {"total_with_tax_and_contingency_usd": estimate})
        blockers.extend(f"{sid}:{b}" for b in quote_blockers)
        if quote is None:
            quotes_complete = False
        else:
            quote_total += quote
        ident = session.get("host_id")
        host = hosts.get(ident)
        if host is None:
            blockers.append(f"{sid}:unknown_host")
            continue
        start = timestamp(session["start_at"])
        try:
            end = start + timedelta(minutes=float(amount(plan["session_minutes"])))
            for point, when in (("now", now), ("start", start)):
                blockers.extend(f"{sid}:{point}:{b}" for b in host_screen(host, when.isoformat())["blockers"])
            for key in required_evidence(host):
                evidence = host.get("evidence", {}).get(key, {})
                if not isinstance(evidence, dict) or timestamp(evidence["valid_until"]) < end:
                    blockers.append(f"{sid}:evidence_does_not_cover_session:{key}")
            if (plan.get("quote_host_id") != ident or plan.get("quote_provider") != host.get("provider")
                    or plan.get("quote_storage_id") != session["storage_id"]
                    or not isinstance(plan.get("quote_reference"), str) or not plan["quote_reference"].strip()):
                blockers.append(f"{sid}:quote_binding_unverified")
        except (KeyError, TypeError, ValueError, OverflowError):
            blockers.append(f"{sid}:invalid_host_or_session_evidence")
    if quotes_complete and quote_total > amount(schedule["budget_usd"]):
        blockers.append("quoted_schedule_budget_exceeded")
    return dict(schema="daedalus.app_cloud_bundle_review.v1", status="blocked" if blockers else "ready_for_manual_review",
                blockers=blockers, total_usd=result["total_usd"], budget_usd=result["budget_usd"],
                quoted_max_total_usd=str(quote_total) if quotes_complete else None,
                spending_authorized=False, evidence_authenticity_verified=False,
                scope="Checks declared host, quote, storage and validity bindings only. No resources are created.")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("bundle", type=Path, help="Private local planning evidence")
    p.add_argument("--as-of", required=True)
    args = p.parse_args()
    print(json.dumps(review(json.loads(args.bundle.read_text()), args.as_of), indent=2))
