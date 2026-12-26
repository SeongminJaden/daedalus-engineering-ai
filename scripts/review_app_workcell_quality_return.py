"""Review APP workcell quality only after declared closed-session binding."""
import argparse
import json
from pathlib import Path

from scripts.review_app_motion_return import review as bind_session
from scripts.review_workcell_motion_receipt import MAX_BYTES
from scripts.review_workcell_motion_camera_quality import audit
from scripts.prepare_complex_workcell_motion import build
from scripts.review_workcell_motion_receipt import sha
from scripts.workcell_bushing_witness import measure_bound


def review(bundle, receipt, cloud_bytes, candidate, plan_as_of, bushing_witness=False):
    if len(candidate) > MAX_BYTES:
        raise ValueError("Candidate exceeds local size limit")
    bound = bind_session(bundle, receipt, cloud_bytes, candidate, plan_as_of)
    result = dict(schema="daedalus.app_workcell_quality_return.v1", status=bound["status"],
                  blockers=bound["blockers"], quality=None, evidence_authenticity_verified=False,
                  spending_authorized=False)
    if bound["status"] != "declared_bound":
        return result
    quality = audit(candidate)
    motion = bound["motion_review"]
    if (quality["source_sha256"] != motion["source_sha256"] or
            quality["candidate_sha256"] != motion["output_sha256"]):
        raise ValueError("Quality identity mismatch")
    result.update(quality=quality, run_id=motion["run_id"], cloud_receipt_sha256=bound["cloud_receipt_sha256"])
    if bushing_witness:
        source, _ = build()
        if sha(source) != motion["source_sha256"]:
            raise ValueError("Witness source identity mismatch")
        result["bushing_witness"] = measure_bound(source, candidate)
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("bundle", "receipt", "cloud", "candidate"):
        p.add_argument(name, type=Path)
    p.add_argument("--plan-as-of", required=True)
    p.add_argument("--bushing-witness", action="store_true")
    args = p.parse_args()
    if args.candidate.stat().st_size > MAX_BYTES:
        p.error("Candidate exceeds local size limit")
    result = review(json.loads(args.bundle.read_bytes()), json.loads(args.receipt.read_bytes()),
                    args.cloud.read_bytes(), args.candidate.read_bytes(), args.plan_as_of, args.bushing_witness)
    print(json.dumps(result, indent=2, allow_nan=False))
