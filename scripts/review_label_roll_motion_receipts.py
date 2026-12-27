"""Review declared WEB and APP label-roll motion returns under matched settings."""
import argparse
import json
from pathlib import Path

from scripts import audit_label_roll_motion as motion
from scripts import review_workcell_label_roll as binding
from scripts.prepare_workcell_label_roll_motion import MOTION_SHA


def compare(web_receipt, web_blob, bundle, app_receipt, cloud_bytes, app_blob, as_of,
            camera=False, jaw_sync=False, jaw_connectivity=False):
    result = dict(schema="daedalus.label_roll_motion_paired.v1", status="review_required",
                  blockers=[], evidence_authenticity_verified=False, spending_authorized=False)
    for field in ("input_sha256", "build", "preset", "settings_sha256"):
        if not web_receipt.get(field) or web_receipt.get(field) != app_receipt.get(field):
            result["blockers"].append("unmatched_" + field)
    if not web_receipt.get("run_id") or web_receipt.get("run_id") == app_receipt.get("run_id"):
        result["blockers"].append("run_identity")
    if result["blockers"]:
        return result
    try:
        binding.bind_receipt(web_receipt, web_blob, "web", MOTION_SHA)
        binding.bind_receipt(app_receipt, app_blob, "app", MOTION_SHA)
        plan = binding.bind_app_cloud(app_receipt, bundle, cloud_bytes, as_of)
        if plan["status"] != "declared_closed" or plan["blockers"]:
            result["blockers"].extend(plan["blockers"] or ["cloud_not_closed"])
            return result
        web, app = motion.compare(web_blob), motion.compare(app_blob)
    except (ValueError, TypeError, KeyError, AttributeError, UnicodeError) as exc:
        result["blockers"].append("invalid_or_mismatched_evidence")
        return result
    if web["source_sha256"] != MOTION_SHA or app["source_sha256"] != MOTION_SHA:
        result["blockers"].append("source_mismatch")
        return result
    rows = {}
    for name in motion.TRACKS:
        a, b = web["tracks"].get(name, {}), app["tracks"].get(name, {})
        x, y = a.get("max_error_mm"), b.get("max_error_mm")
        rows[name] = dict(web_status=a.get("status", "unresolved"), app_status=b.get("status", "unresolved"),
                          web_worst_time_s=a.get("worst_time_s"), app_worst_time_s=b.get("worst_time_s"),
                          app_minus_web_mm=float(y-x) if x is not None and y is not None else None)
    result.update(status="declared_paired", source_sha256=MOTION_SHA,
                  web_run_id=web_receipt["run_id"], app_run_id=app_receipt["run_id"],
                  web_output_sha256=web["candidate_sha256"], app_output_sha256=app["candidate_sha256"],
                  web_status=web["status"], app_status=app["status"], tracks=rows,
                  scope="Declared matched settings and source-relative root translations only. "
                        "Geometry, runtime playback and causal attribution remain unverified.")
    if camera:
        from scripts import review_label_roll_motion_camera as camera_review
        a, b = camera_review.compare(web_blob), camera_review.compare(app_blob)
        result["camera"] = dict(web_status=a["status"], app_status=b["status"], views={})
        if a["status"] == b["status"] == "compared":
            for view in a["views"]:
                result["camera"]["views"][view] = [
                    dict(time_s=x["time_s"], web_lost_visible=x["lost_visible"],
                         app_lost_visible=y["lost_visible"], web_gained_visible=x["gained_visible"],
                         app_gained_visible=y["gained_visible"], web_unresolved=x["unresolved"],
                         app_unresolved=y["unresolved"])
                    for x, y in zip(a["views"][view], b["views"][view], strict=True)]
        result["camera"]["scope"] = "Sampled source-relative lip visibility; no rendered detection claim."
    if jaw_sync:
        from scripts import review_label_roll_jaw_sync as sync
        result["jaw_sync"] = {}
        for name, blob in (("web", web_blob), ("app", app_blob)):
            review = sync.compare(blob)
            result["jaw_sync"][name] = {k: review.get(k) for k in
                                        ("status", "max_error_mm", "worst_time_s", "seconds_over_threshold", "reason")}
        result["jaw_sync"]["scope"] = "Source-relative projected root centering only. Contact and forces remain unverified."
    if jaw_connectivity:
        from scripts import review_label_roll_jaw_connectivity as connectivity
        result["jaw_connectivity"] = {}
        for name, blob in (("web", web_blob), ("app", app_blob)):
            review = connectivity.compare(blob)
            result["jaw_connectivity"][name] = {k: review[k] for k in
                                               ("status", "source", "candidate", "disconnected")}
        result["jaw_connectivity"]["scope"] = "Welded right-jaw bind geometry only. Mechanical strength remains unverified."
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("web_receipt", "web_glb", "app_bundle", "app_receipt", "cloud_receipt", "app_glb"):
        p.add_argument(name, type=Path)
    p.add_argument("--plan-as-of", required=True)
    p.add_argument("--camera", action="store_true", help="Also compare sampled source-relative lip visibility")
    p.add_argument("--jaw-sync", action="store_true", help="Also compare source-relative jaw centering over time")
    p.add_argument("--jaw-connectivity", action="store_true", help="Also compare welded right-jaw connectivity")
    a = p.parse_args()
    if any(path.stat().st_size > motion.MAX_BYTES for path in (a.web_glb, a.app_glb)):
        p.error("Candidate exceeds local size limit")
    result = compare(json.loads(a.web_receipt.read_bytes()), a.web_glb.read_bytes(),
                     json.loads(a.app_bundle.read_bytes()), json.loads(a.app_receipt.read_bytes()),
                     a.cloud_receipt.read_bytes(), a.app_glb.read_bytes(), a.plan_as_of,
                     camera=a.camera, jaw_sync=a.jaw_sync, jaw_connectivity=a.jaw_connectivity)
    print(json.dumps(result, indent=2, allow_nan=False))
