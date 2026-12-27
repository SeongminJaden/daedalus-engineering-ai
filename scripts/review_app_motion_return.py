"""Review an APP motion return against declared closed-session evidence."""
import argparse
import hashlib
import json
from pathlib import Path

from scripts.review_app_planned_receipt import review as planned_review
from scripts.review_workcell_motion_receipt import bind, review as motion_review


def review(bundle, motion_receipt, cloud_bytes, candidate, plan_as_of, geometry=False, pointwise_clearance_mm=None):
    blockers = []
    result = dict(schema="daedalus.app_motion_return_review.v1", status="review_required",
                  blockers=blockers, evidence_authenticity_verified=False, spending_authorized=False)
    if motion_receipt.get("track") != "APP":
        blockers.append("not_app")
        return result
    cloud_sha = hashlib.sha256(cloud_bytes).hexdigest()
    if motion_receipt.get("cloud_receipt_sha256") != cloud_sha:
        blockers.append("cloud_receipt_hash_mismatch")
        return result
    try:
        cloud = json.loads(cloud_bytes)
        session_id = motion_receipt.get("cloud_session_id")
        if not session_id or cloud.get("session_id") != session_id:
            blockers.append("cloud_session_mismatch")
            return result
        if not motion_receipt.get("cloud_run_id") or motion_receipt["cloud_run_id"] != cloud.get("run_id"):
            blockers.append("cloud_run_mismatch")
            return result
        plan = planned_review(bundle, session_id, cloud, plan_as_of)
        blockers.extend(plan["blockers"])
        if plan["status"] != "declared_closed" or blockers:
            if not blockers:
                blockers.append("cloud_closure_unverified")
            return result
        bind(motion_receipt, candidate)
    except (ValueError, TypeError, KeyError, AttributeError, UnicodeError):
        blockers.append("invalid_or_mismatched_evidence")
        return result
    result["motion_review"] = motion_review(motion_receipt, candidate, geometry,
                                            pointwise_clearance_mm=pointwise_clearance_mm)
    result.update(status="declared_bound", cloud_receipt_sha256=cloud_sha,
                  scope="Declared closed-session and motion evidence only. No service or hardware is authenticated.")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bundle", type=Path)
    parser.add_argument("motion_receipt", type=Path)
    parser.add_argument("cloud_receipt", type=Path)
    parser.add_argument("candidate", type=Path)
    parser.add_argument("--plan-as-of", required=True)
    parser.add_argument("--geometry", action="store_true")
    parser.add_argument("--pointwise-clearance-mm", type=float)
    args = parser.parse_args()
    result = review(json.loads(args.bundle.read_bytes()), json.loads(args.motion_receipt.read_bytes()),
                    args.cloud_receipt.read_bytes(), args.candidate.read_bytes(), args.plan_as_of, args.geometry,
                    args.pointwise_clearance_mm)
    print(json.dumps(result, indent=2, allow_nan=False))
