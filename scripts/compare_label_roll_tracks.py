"""Compare declared, matched WEB and APP returns without treating them as verified service evidence."""
import argparse
import json
from pathlib import Path

from scripts.review_label_roll_texture_receipt import pair
from scripts.review_workcell_label_roll import MAX_BYTES


def summary(review):
    texture, motion, mip, scale = (review[k] for k in ("review", "motion", "mips", "scale"))
    if (texture.get("status") != "compared" or motion.get("status") != "compared"
            or mip.get("status") != "compared" or scale.get("status") not in
            ("consistent_distances", "shared_scale_change", "local_or_nonuniform_change")):
        return None
    visible_ids = {i for rows in mip["views"].values() for row in rows for i in row["attenuated_probe_ids"]}
    return dict(changed_rgb_probes=texture["changed_rgb"], mean_absolute_rgb_error=texture["mean_absolute_rgb_error"],
                max_root_motion_error_mm=max(r["max_error_mm"] for r in motion["tracks"].values()),
                attenuated_source_visible_probe_ids=sorted(visible_ids),
                rest_distance_status=scale["status"], median_rest_scale=scale["median_scale"],
                max_scale_residual=scale["max_relative_residual"])


def compare(web_receipt, web_candidate, app_receipt, app_candidate, bundle, cloud_bytes, plan_as_of):
    result = pair(web_receipt, web_candidate, app_receipt, app_candidate, bundle, cloud_bytes, plan_as_of,
                  mips=True, scale=True)
    output = dict(schema="daedalus.label_roll_track_comparison.v1", status="review_required",
                  evidence_authenticity_verified=False, spending_authorized=False,
                  scope="Matched declared settings and source. Static texture, sampled source-visible cues, "
                        "root motion and rest centroid distances. No rendered detection or service authenticity verified.")
    if result["status"] != "declared_pair":
        return dict(output, blockers=result["app"].get("blockers", ["unbound_track"]))
    web, app = summary(result["web"]), summary(result["app"])
    if web is None or app is None:
        return dict(output, blockers=["incomplete_local_measurement"], web=web, app=app)
    return dict(output, status="declared_comparison", web=web, app=app,
                run_ids={track: result[track]["run_id"] for track in ("web", "app")},
                settings_sha256=result["web"]["settings_sha256"],
                app_minus_web=dict(mean_absolute_rgb_error=app["mean_absolute_rgb_error"]-web["mean_absolute_rgb_error"],
                                   max_root_motion_error_mm=app["max_root_motion_error_mm"]-web["max_root_motion_error_mm"],
                                   median_rest_scale=app["median_rest_scale"]-web["median_rest_scale"]))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("web-receipt", "web-glb", "app-receipt", "app-glb", "app-bundle", "cloud-receipt"):
        p.add_argument("--"+name, required=True, type=Path)
    p.add_argument("--plan-as-of", required=True)
    a = p.parse_args()
    if any(p.stat().st_size > MAX_BYTES for p in (a.web_glb, a.app_glb)):
        p.error("Candidate exceeds local size limit")
    result = compare(json.loads(a.web_receipt.read_text()), a.web_glb.read_bytes(),
                     json.loads(a.app_receipt.read_text()), a.app_glb.read_bytes(),
                     json.loads(a.app_bundle.read_text()), a.cloud_receipt.read_bytes(), a.plan_as_of)
    print(json.dumps(result, indent=2, allow_nan=False))
