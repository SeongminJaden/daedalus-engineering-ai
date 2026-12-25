"""Bind planned APP sessions to host-specific evidence and quotes for manual review."""
import argparse
from datetime import timedelta
import json
from pathlib import Path

from scripts.check_app_cloud_schedule import audit as schedule_audit
from scripts.check_app_cloud_session_plan import amount, timestamp
from scripts.check_app_host_evidence import REQUIRED, screen as host_screen


def review(bundle, as_of):
    if bundle.get("schema") != "daedalus.app_cloud_bundle.v1":
        raise ValueError("Unsupported bundle")
    now = timestamp(as_of)
    schedule = bundle["schedule"]
    result = schedule_audit(schedule, now)
    blockers = list(result["blockers"])
    hosts = {}
    for host in bundle["hosts"]:
        ident = host.get("host_id")
        if not isinstance(ident, str) or not ident.strip() or ident in hosts:
            raise ValueError("Missing or duplicate host identity")
        hosts[ident] = host
    for session in schedule["sessions"]:
        sid, plan = session["session_id"], session["plan"]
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
            for key in REQUIRED:
                evidence = host.get("evidence", {}).get(key, {})
                if not isinstance(evidence, dict) or timestamp(evidence["valid_until"]) < end:
                    blockers.append(f"{sid}:evidence_does_not_cover_session:{key}")
            if (plan.get("quote_host_id") != ident or plan.get("quote_provider") != host.get("provider")
                    or plan.get("quote_storage_id") != session["storage_id"]
                    or not isinstance(plan.get("quote_reference"), str) or not plan["quote_reference"].strip()):
                blockers.append(f"{sid}:quote_binding_unverified")
        except (KeyError, TypeError, ValueError, OverflowError):
            blockers.append(f"{sid}:invalid_host_or_session_evidence")
    return dict(schema="daedalus.app_cloud_bundle_review.v1", status="blocked" if blockers else "ready_for_manual_review",
                blockers=blockers, total_usd=result["total_usd"], budget_usd=result["budget_usd"],
                spending_authorized=False, evidence_authenticity_verified=False,
                scope="Checks declared host, quote, storage and validity bindings only. No resources are created.")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("bundle", type=Path, help="Private local planning evidence")
    p.add_argument("--as-of", required=True)
    args = p.parse_args()
    print(json.dumps(review(json.loads(args.bundle.read_text()), args.as_of), indent=2))
