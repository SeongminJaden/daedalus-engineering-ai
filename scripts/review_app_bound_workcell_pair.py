"""Review paired APP outputs only after binding each declared closed cloud session."""
import argparse
import hashlib
import json
from pathlib import Path

from scripts.bind_app_workcell_plan import bind
from scripts.plan_app_workcell_pair import CASES
from scripts.review_app_planned_receipt import review as planned_review
from scripts.review_app_workcell_pair import review as pair_review


def review(bundle, receipts, clouds, outputs, settings_bytes, build, as_of, support_accel_xz=None, support_direction_xz=None, **options):
    result = dict(schema="daedalus.app_bound_workcell_pair.v1", status="review_required",
                  blockers=[], comparison=None, spending_authorized=False,
                  evidence_authenticity_verified=False)
    blockers = result["blockers"]
    try:
        bind(receipts, settings_bytes, build)
        if (len(receipts) != len(CASES) or set(outputs) != set(CASES)
                or any(row["status"] != "completed" for row in receipts)):
            blockers.append("completed_pair_required")
            return result
        ids = [row.get("cloud_session_id") for row in receipts]
        if (any(not isinstance(s, str) or not s.strip() for s in ids)
                or len(set(ids)) != len(ids) or set(clouds) != set(ids)):
            blockers.append("distinct_cloud_sessions_required")
            return result
        cloud_runs = set()
        for row in receipts:
            sid = row["cloud_session_id"]
            raw = clouds[sid]
            if hashlib.sha256(raw).hexdigest() != row.get("cloud_receipt_sha256"):
                blockers.append("cloud_hash_mismatch:" + sid)
                continue
            cloud = json.loads(raw)
            cloud_run = cloud.get("run_id")
            if (cloud.get("session_id") != sid or not isinstance(cloud_run, str)
                    or not cloud_run or cloud_run in cloud_runs
                    or row.get("cloud_run_id") != cloud_run):
                blockers.append("cloud_identity_mismatch:" + sid)
                continue
            cloud_runs.add(cloud_run)
            if hashlib.sha256(outputs[row["file"]]).hexdigest() != row["output_sha256"]:
                blockers.append("output_hash_mismatch:" + row["file"])
            checked = planned_review(bundle, sid, cloud, as_of)
            if checked["status"] != "declared_closed":
                blockers.extend(sid + ":" + b for b in checked["blockers"])
                if not checked["blockers"]:
                    blockers.append("closure_unverified:" + sid)
    except (ValueError, TypeError, KeyError, AttributeError, UnicodeError, OSError):
        blockers.append("invalid_or_mismatched_evidence")
    if blockers:
        return result
    result["comparison"] = pair_review(receipts, outputs, **options)
    if support_accel_xz is not None or support_direction_xz is not None:
        from scripts.screen_workcell_bushing_support import SOURCE, compare as support_compare
        result["bushing_support"] = support_compare(outputs[SOURCE], accel_xz=support_accel_xz, direction_xz=support_direction_xz)
    result["status"] = "declared_bound"
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("bundle", type=Path)
    p.add_argument("receipts", type=Path)
    p.add_argument("cloud_files", type=Path, help="Private JSON mapping session IDs to receipt file paths")
    p.add_argument("outputs", type=Path, help="Private JSON mapping source names to output file paths")
    p.add_argument("settings", type=Path)
    p.add_argument("--build", required=True)
    p.add_argument("--plan-as-of", required=True)
    p.add_argument("--support-accel-xz", type=float, nargs=2, metavar=("AX", "AZ"))
    p.add_argument("--support-direction-xz", type=float, nargs=2, metavar=("DX", "DZ"))
    args = p.parse_args()
    def files(path):
        return {k: (path.parent / v).read_bytes() for k, v in json.loads(path.read_bytes()).items()}
    result = review(json.loads(args.bundle.read_bytes()), json.loads(args.receipts.read_bytes()),
                    files(args.cloud_files), files(args.outputs), args.settings.read_bytes(),
                    args.build, args.plan_as_of, support_accel_xz=args.support_accel_xz,
                    support_direction_xz=args.support_direction_xz,
                    include_camera=True, include_topology=True)
    print(json.dumps(result, indent=2, allow_nan=False))
