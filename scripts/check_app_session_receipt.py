"""Review a manually supplied APP cloud-session receipt without changing resources."""
import argparse
from datetime import timedelta
from decimal import Decimal
import json
from pathlib import Path

from scripts.check_app_cloud_session_plan import amount, timestamp


def review(record):
    if record.get("schema") != "daedalus.app_cloud_session_receipt.v1":
        raise ValueError("Unsupported receipt")
    blockers = []
    for key in ("launch_verified", "deallocation_verified", "inventory_complete", "billing_complete"):
        if record.get(key) is not True:
            blockers.append("unverified:" + key)
    for key in ("run_id", "host_id", "deallocation_reference"):
        if not isinstance(record.get(key),str) or not record[key].strip():
            blockers.append("missing:" + key)
    start = timestamp(record["started_at"])
    deadline = timestamp(record["shutdown_deadline"])
    stopped = timestamp(record["deallocated_at"])
    if not start < deadline <= start + timedelta(minutes=120):
        blockers.append("invalid_shutdown_deadline")
    if not start <= stopped <= deadline:
        blockers.append("shutdown_outside_deadline")
    resources = record.get("residual_resources")
    if not isinstance(resources,list):
        raise ValueError("Resource inventory required")
    ids = set()
    for resource in resources:
        ident = resource.get("id")
        if not isinstance(ident,str) or not ident or ident in ids:
            raise ValueError("Missing or duplicate resource ID")
        ids.add(ident)
        if resource.get("status") != "deleted":
            blockers.append("residual_resource:" + ident)
        if resource.get("cleanup_verified") is not True:
            blockers.append("cleanup_unverified:" + ident)
    charges = record.get("charges")
    if not isinstance(charges,list):
        raise ValueError("Charge list required")
    seen, posted, pending = set(), Decimal(0), Decimal(0)
    for charge in charges:
        ident = charge.get("id")
        if not isinstance(ident,str) or not ident or ident in seen:
            raise ValueError("Missing or duplicate charge ID")
        seen.add(ident)
        if charge.get("run_id") != record.get("run_id"):
            raise ValueError("Charge belongs to another run")
        if charge.get("host_id") != record.get("host_id"):
            raise ValueError("Charge belongs to another host")
        if charge.get("currency") != "USD" or charge.get("category") not in (
                "compute","storage","network","license","tax","other"):
            raise ValueError("Unsupported charge")
        value = amount(charge.get("usd"))
        state = charge.get("status")
        if state == "posted":
            posted += value
        elif state == "pending":
            pending += value
        elif state != "void":
            raise ValueError("Unknown charge status")
    if posted + pending == 0 and record.get("zero_cost_verified") is not True:
        blockers.append("zero_cost_unverified")
    if pending:
        blockers.append("billing_pending")
    quote = amount(record.get("quoted_max_usd"))
    if posted + pending > quote:
        blockers.append("quote_exceeded")
    return dict(schema="daedalus.app_cloud_session_review.v1",
                status="review_required" if blockers else "declared_closed",
                blockers=blockers, posted_usd=str(posted), pending_usd=str(pending),
                elapsed_seconds=(stopped-start).total_seconds(),
                resource_actions_taken=False, evidence_authenticity_verified=False,
                spending_authorized=False)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("receipt", type=Path, help="Private local receipt JSON")
    args = p.parse_args()
    print(json.dumps(review(json.loads(args.receipt.read_text())), indent=2))
