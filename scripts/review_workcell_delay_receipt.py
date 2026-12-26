"""Apply the directed delay screen to a manually bound WEB or APP return."""
import argparse
import json
from pathlib import Path

from scripts.review_workcell_transition_return import compare
from scripts.review_app_transition_return import review as review_app
from scripts.screen_workcell_transition_delay import screen


def review_web(receipt, candidate, max_delay_s):
    if receipt.get("track") != "WEB":
        raise ValueError("WEB receipt required")
    comparison = compare(candidate, receipt)
    return dict(schema="daedalus.web_delay_receipt.v1", status="declared_bound",
                comparison=comparison, delay_screen=screen(comparison, max_delay_s),
                service_provenance_verified=False)


def review_desktop(bundle, receipt, cloud_bytes, candidate, as_of, max_delay_s):
    result = review_app(bundle, receipt, cloud_bytes, candidate, as_of)
    screen_result = None
    if result["status"] == "declared_bound":
        screen_result = screen(result["transition_review"], max_delay_s)
    return dict(schema="daedalus.app_delay_receipt.v1", status=result["status"],
                blockers=result["blockers"], delay_screen=screen_result,
                evidence_authenticity_verified=False, spending_authorized=False)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("receipt", type=Path)
    p.add_argument("candidate", type=Path)
    p.add_argument("--max-delay-s", required=True, type=float)
    p.add_argument("--bundle", type=Path)
    p.add_argument("--cloud", type=Path)
    p.add_argument("--plan-as-of")
    args = p.parse_args()
    receipt, candidate = json.loads(args.receipt.read_bytes()), args.candidate.read_bytes()
    if receipt.get("track") == "APP":
        if not all((args.bundle, args.cloud, args.plan_as_of)):
            p.error("APP requires bundle, cloud and plan-as-of")
        result = review_desktop(json.loads(args.bundle.read_bytes()), receipt,
                                args.cloud.read_bytes(), candidate, args.plan_as_of, args.max_delay_s)
    else:
        result = review_web(receipt, candidate, args.max_delay_s)
    print(json.dumps(result, indent=2, allow_nan=False))
