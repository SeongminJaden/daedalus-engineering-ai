"""Review APP clearance transitions only after declared cloud evidence is bound."""
import argparse
import hashlib
import json
from pathlib import Path

from scripts.review_app_planned_receipt import review as planned_review
from scripts.review_workcell_motion_receipt import bind
from scripts.review_workcell_transition_return import compare


def review(bundle, motion_receipt, cloud_bytes, candidate, plan_as_of, tolerance_s=.005):
    blockers=[]
    result=dict(schema="daedalus.app_transition_return.v1",status="review_required",
                blockers=blockers,spending_authorized=False,evidence_authenticity_verified=False)
    if motion_receipt.get("track")!="APP":
        blockers.append("not_app")
        return result
    if motion_receipt.get("cloud_receipt_sha256")!=hashlib.sha256(cloud_bytes).hexdigest():
        blockers.append("cloud_receipt_hash_mismatch")
        return result
    try:
        cloud=json.loads(cloud_bytes)
        session=motion_receipt.get("cloud_session_id")
        if not session or cloud.get("session_id")!=session:
            blockers.append("cloud_session_mismatch")
            return result
        planned=planned_review(bundle,session,cloud,plan_as_of)
        blockers.extend(planned["blockers"])
        if planned["status"]!="declared_closed" or blockers:
            if not blockers:
                blockers.append("cloud_closure_unverified")
            return result
        bind(motion_receipt,candidate)
    except (ValueError,TypeError,KeyError,AttributeError,UnicodeError):
        blockers.append("invalid_or_mismatched_evidence")
        return result
    result.update(status="declared_bound",transition_review=compare(candidate,motion_receipt,tolerance_s),
                  scope="Declared closed-session binding and source-surface transition review only. "
                        "No provider, service output or hardware is authenticated.")
    return result


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("bundle",type=Path)
    p.add_argument("motion_receipt",type=Path)
    p.add_argument("cloud_receipt",type=Path)
    p.add_argument("candidate",type=Path)
    p.add_argument("--plan-as-of",required=True)
    p.add_argument("--tolerance-s",type=float,default=.005)
    args=p.parse_args()
    result=review(json.loads(args.bundle.read_bytes()),json.loads(args.motion_receipt.read_bytes()),
                  args.cloud_receipt.read_bytes(),args.candidate.read_bytes(),args.plan_as_of,args.tolerance_s)
    print(json.dumps(result,indent=2,allow_nan=False))
