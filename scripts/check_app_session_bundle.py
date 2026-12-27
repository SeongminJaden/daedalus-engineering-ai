"""Cross-check a declared APP host and cloud quote before manual review."""
import argparse
from datetime import timedelta
import json
from pathlib import Path

from scripts.check_app_cloud_session_plan import amount, quote_bounds, screen as screen_plan, timestamp
from scripts.check_app_host_evidence import screen as screen_host


def screen(bundle, as_of):
    if bundle.get("schema") != "daedalus.app_session_bundle.v1":
        raise ValueError("Unsupported session bundle")
    now = timestamp(as_of)
    host, plan = bundle["host"], bundle["plan"]
    h = screen_host(host, as_of)
    p = screen_plan(plan, now)
    blockers = ["host:" + b for b in h["blockers"]] + ["plan:" + b for b in p["blockers"]]
    _, quote_blockers = quote_bounds(plan, p["estimate"])
    blockers.extend("plan:" + b for b in quote_blockers)
    if (not host.get("host_id") or plan.get("quote_host_id") != host.get("host_id")
            or not host.get("provider") or plan.get("quote_provider") != host.get("provider")
            or not bundle.get("storage_id") or plan.get("quote_storage_id") != bundle.get("storage_id")
            or not isinstance(plan.get("quote_reference"), str) or not plan["quote_reference"].strip()):
        blockers.append("quote_host_storage_binding_unverified")
    try:
        minutes = amount(plan.get("session_minutes"))
        if minutes > 120:
            raise ValueError("Duration exceeds bounded session")
        end = now + timedelta(seconds=float(minutes * 60))
        if timestamp(plan["quote_valid_until"]) < end:
            blockers.append("quote_expires_during_session")
        for key, item in host.get("evidence", {}).items():
            if item.get("verified") is True and timestamp(item["valid_until"]) < end:
                blockers.append("host_evidence_expires_during_session:" + key)
    except (KeyError, TypeError, ValueError, ArithmeticError):
        blockers.append("session_window_unverified")
    return dict(schema="daedalus.app_session_bundle_screen.v1",
                status="blocked" if blockers else "ready_for_manual_review",
                blockers=blockers, estimate=p["estimate"], resource_actions_taken=False,
                spending_authorized=False, evidence_authenticity_verified=False,
                scope="Cross-bound declarations only. Live account approval, quote, credit balance and "
                      "explicit user authorization still require independent verification.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bundle", type=Path, help="Private local evidence JSON")
    parser.add_argument("--as-of", required=True)
    args = parser.parse_args()
    print(json.dumps(screen(json.loads(args.bundle.read_text()), args.as_of), indent=2))
