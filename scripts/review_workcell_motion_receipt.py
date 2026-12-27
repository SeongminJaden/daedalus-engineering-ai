"""Review a manually supplied motion return with a source-bound receipt."""
import argparse
import hashlib
import json
from pathlib import Path

from scripts.audit_complex_workcell_motion_return import audit as motion_review
from scripts.compare_workcell_camera_exposure import compare as exposure_review
from scripts.plan_app_workcell_pair import digest
from scripts.prepare_complex_workcell_motion import build
from scripts.screen_workcell_pin_separation import compare as separation_review

MAX_BYTES = 256 * 1024 * 1024


def sha(blob):
    return hashlib.sha256(blob).hexdigest()


def bind(receipt, candidate):
    source, _ = build()
    if len(candidate) > MAX_BYTES:
        raise ValueError("Candidate exceeds local size limit")
    if (receipt.get("schema") != "daedalus.workcell_motion_receipt.v1"
            or receipt.get("track") not in ("WEB", "APP")
            or receipt.get("status") != "completed"
            or receipt.get("source_sha256") != sha(source)
            or receipt.get("output_sha256") != sha(candidate)
            or not digest(receipt.get("settings_sha256"))
            or not all(isinstance(receipt.get(k), str) and receipt[k].strip()
                       for k in ("run_id", "build"))):
        raise ValueError("Incomplete or mismatched manual receipt")
    if receipt["track"] == "APP" and (
            not isinstance(receipt.get("cloud_session_id"), str) or not receipt["cloud_session_id"].strip()
            or not digest(receipt.get("cloud_receipt_sha256"))):
        raise ValueError("APP requires declared cloud session and receipt identity")
    return source


def review(receipt, candidate, geometry=False, clearance_change_mm=None, pointwise_clearance_mm=None):
    bind(receipt, candidate)
    motion = motion_review(candidate)
    exposure = exposure_review(candidate)
    separation = separation_review(candidate)
    result = dict(schema="daedalus.workcell_motion_receipt_review.v1", track=receipt["track"],
                  run_id=receipt["run_id"], build=receipt["build"], settings_sha256=receipt["settings_sha256"],
                  source_sha256=receipt["source_sha256"], output_sha256=sha(candidate),
                  motion=motion["tracks"], exposure=exposure["rows"], separation=separation,
                  service_provenance_verified=False,
                  scope="Declared manual receipt and source-relative motion checks. "
                        "No service, GPU, credit or physical result is authenticated.")
    if clearance_change_mm is not None or pointwise_clearance_mm is not None:
        from scripts.screen_workcell_clearance_change import compare, screen
        bounds = compare(candidate)
        if clearance_change_mm is not None:
            result["clearance_change"] = screen(bounds, clearance_change_mm)
        if pointwise_clearance_mm is not None:
            from scripts.screen_workcell_pointwise_clearance import screen as pointwise_screen
            result["pointwise_clearance"] = pointwise_screen(bounds, pointwise_clearance_mm)
    if geometry:
        from scripts.review_complex_workcell_return import review as geometry_review
        result["geometry"] = geometry_review("complex-workcell-002.glb", candidate)
    return result


def control():
    animated, frozen = build()
    receipt = dict(schema="daedalus.workcell_motion_receipt.v1", track="WEB", status="completed",
                   source_sha256=sha(animated), output_sha256=sha(frozen),
                   settings_sha256=sha(b"synthetic frozen control"), run_id="synthetic-frozen",
                   build="synthetic control")
    result = review(receipt, frozen)
    rows = [r for r in result["exposure"] if r["status"] == "sampled"]
    return dict(schema="daedalus.workcell_motion_receipt_control.v1", synthetic=True,
                source_sha256=result["source_sha256"], output_sha256=result["output_sha256"],
                motion=result["motion"], sampled_exposures=len(rows),
                max_centroid_error_px=max(r["centroid_error_px"] for r in rows),
                relative_translation_error_mm=result["separation"]["max_relative_translation_error_mm"],
                service_provenance_verified=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("receipt", type=Path, nargs="?")
    parser.add_argument("candidate", type=Path, nargs="?")
    parser.add_argument("--geometry", action="store_true")
    parser.add_argument("--clearance-change-mm", type=float, help="Optional interval-minimum surface clearance change cap")
    parser.add_argument("--pointwise-clearance-mm", type=float, help="Optional same-time surface clearance change cap")
    args = parser.parse_args()
    if bool(args.receipt) != bool(args.candidate) or ((args.geometry or args.clearance_change_mm is not None or args.pointwise_clearance_mm is not None) and not args.receipt):
        parser.error("Provide both receipt and candidate for a return review")
    result = review(json.loads(args.receipt.read_text()), args.candidate.read_bytes(), args.geometry, args.clearance_change_mm, args.pointwise_clearance_mm) if args.receipt else control()
    print(json.dumps(result, indent=2, allow_nan=False))
