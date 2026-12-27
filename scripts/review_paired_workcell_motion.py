"""Compare declared WEB and APP motion returns under matched settings."""
import argparse
import json
import math
from pathlib import Path

from scripts.review_app_motion_return import review as app_review
from scripts.review_workcell_motion_receipt import bind, review as web_review


def finite(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def compare(web_receipt, web_bytes, bundle, app_receipt, cloud_bytes, app_bytes, plan_as_of):
    result = dict(schema="daedalus.paired_workcell_motion.v1", status="review_required",
                  blockers=[], service_provenance_verified=False, spending_authorized=False)
    if web_receipt.get("track") != "WEB" or app_receipt.get("track") != "APP":
        result["blockers"].append("track_mismatch")
        return result
    for field in ("source_sha256", "build", "settings_sha256"):
        if not web_receipt.get(field) or web_receipt.get(field) != app_receipt.get(field):
            result["blockers"].append("unmatched_" + field)
    if not web_receipt.get("run_id") or web_receipt.get("run_id") == app_receipt.get("run_id"):
        result["blockers"].append("run_identity")
    if result["blockers"]:
        return result
    try:
        bind(web_receipt, web_bytes)
        app = app_review(bundle, app_receipt, cloud_bytes, app_bytes, plan_as_of)
        if app["status"] != "declared_bound":
            result["blockers"].extend(app["blockers"] or ["app_binding_unresolved"])
            return result
    except (ValueError, TypeError, KeyError, AttributeError, UnicodeError):
        result["blockers"].append("invalid_or_mismatched_evidence")
        return result
    web = web_review(web_receipt, web_bytes)
    app = app["motion_review"]
    if web["source_sha256"] != app["source_sha256"]:
        result["blockers"].append("review_source_mismatch")
        return result
    def exposures(review):
        rows = review["exposure"]
        mapped = {(r["fps"], r["midpoint_s"], r["node"]): r for r in rows}
        if len(mapped) != len(rows):
            raise ValueError("Duplicate exposure")
        return mapped
    w, a = exposures(web), exposures(app)
    if w.keys() != a.keys():
        result["blockers"].append("unmatched_exposure_grid")
        return result
    paired = []
    for key in sorted(w):
        x, y = w[key], a[key]
        if (x["status"] != "sampled" or y["status"] != "sampled"
                or not finite(x.get("centroid_error_px")) or not finite(y.get("centroid_error_px"))):
            paired.append(dict(key=list(key), status="unresolved"))
            continue
        paired.append(dict(key=list(key), status="sampled", web_error_px=float(x["centroid_error_px"]),
                           app_error_px=float(y["centroid_error_px"]),
                           app_minus_web_px=float(y["centroid_error_px"] - x["centroid_error_px"])))
    motion = {}
    for node in sorted(web["motion"].keys() | app["motion"].keys()):
        x, y = web["motion"].get(node, {}), app["motion"].get(node, {})
        xe, ye = x.get("max_error_mm"), y.get("max_error_mm")
        motion[node] = dict(web_status=x.get("status", "unresolved"), app_status=y.get("status", "unresolved"),
                            app_minus_web_mm=float(ye-xe) if finite(xe) and finite(ye) else None)
    result.update(status="declared_paired", source_sha256=web["source_sha256"],
                  web_output_sha256=web["output_sha256"], app_output_sha256=app["output_sha256"],
                  motion=motion, exposure=paired,
                  scope="Matched declared receipts and source-relative local metrics. Differences do not "
                        "establish causality, identical execution environments or authenticated service results.")
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("web_receipt", "web_glb", "app_bundle", "app_receipt", "cloud_receipt", "app_glb"):
        p.add_argument(name, type=Path)
    p.add_argument("--plan-as-of", required=True)
    a = p.parse_args()
    print(json.dumps(compare(json.loads(a.web_receipt.read_bytes()), a.web_glb.read_bytes(),
                             json.loads(a.app_bundle.read_bytes()), json.loads(a.app_receipt.read_bytes()),
                             a.cloud_receipt.read_bytes(), a.app_glb.read_bytes(), a.plan_as_of),
                     indent=2, allow_nan=False))
