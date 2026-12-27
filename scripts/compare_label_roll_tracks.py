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
    result = dict(changed_rgb_probes=texture["changed_rgb"], mean_absolute_rgb_error=texture["mean_absolute_rgb_error"],
                max_root_motion_error_mm=max(r["max_error_mm"] for r in motion["tracks"].values()),
                attenuated_source_visible_probe_ids=sorted(visible_ids),
                rest_distance_status=scale["status"], median_rest_scale=scale["median_scale"],
                max_scale_residual=scale["max_relative_residual"])
    if "surface_gap" in review:
        gap = review["surface_gap"]
        if gap["status"] != "compared":
            return None
        result["sampled_surface_gap_mm"] = {n: min(r["distance_mm"] for r in rows)
                                            for n, rows in gap["candidate"].items()}
    if any(k in review for k in ("jaw_clearance", "connectivity", "projection", "visibility")):
        jaw, topology = review.get("jaw_clearance"), review.get("connectivity")
        projection = review.get("projection")
        visibility = review.get("visibility")
        if (not jaw or not topology or not projection or not visibility or jaw["status"] != "compared"
                or topology["status"] != "compared" or projection["status"] != "compared"
                or visibility["status"] != "compared"):
            return None
        rows = [r for view in visibility["views"].values() for r in view]
        if not rows or any(r["unresolved"] for r in rows):
            return None
        reasons = ("appearance", "visibility", "appearance_and_visibility")
        result.update(max_projection_error_px=max(r["max_error_px"] for rows in projection["views"].values() for r in rows),
                      visible_cue_occurrences=sum(r["candidate_visible_cues"] for r in rows),
                      lost_visible_cue_occurrences=sum(r["lost_visible_cues"] for r in rows),
                      gained_visible_cue_occurrences=sum(r["gained_visible_cues"] for r in rows),
                      cue_loss_reasons={reason: sum(w["reason"] == reason for r in rows for w in r["losses"])
                                        for reason in reasons},
                      min_jaw_gap_mm=min(r["min_x_gap_mm"] for r in jaw["candidate"].values()),
                      lost_jaw_separation=jaw["lost_separation"],
                      component_counts={n: r["components"] for n, r in topology["candidate"].items()},
                      boundary_counts={n: r["boundary_edges"] for n, r in topology["candidate"].items()})
    return result


def compare(web_receipt, web_candidate, app_receipt, app_candidate, bundle, cloud_bytes, plan_as_of, extended=False,
            surface_gap=False):
    result = pair(web_receipt, web_candidate, app_receipt, app_candidate, bundle, cloud_bytes, plan_as_of,
                  mips=True, scale=True, jaw_clearance=extended, connectivity=extended, projection=extended,
                  visibility=extended, surface_gap=surface_gap)
    output = dict(schema="daedalus.label_roll_track_comparison.v1", status="review_required",
                  evidence_authenticity_verified=False, spending_authorized=False,
                  scope="Matched declared settings and source. Static texture, sampled source-visible cues, "
                        "root motion and rest centroid distances. No rendered detection or service authenticity verified.")
    if result["status"] != "declared_pair":
        return dict(output, blockers=result["app"].get("blockers", ["unbound_track"]))
    web, app = summary(result["web"]), summary(result["app"])
    if web is None or app is None:
        return dict(output, blockers=["incomplete_local_measurement"], web=web, app=app)
    result = dict(output, status="declared_comparison", web=web, app=app,
                run_ids={track: result[track]["run_id"] for track in ("web", "app")},
                settings_sha256=result["web"]["settings_sha256"],
                app_minus_web=dict(mean_absolute_rgb_error=app["mean_absolute_rgb_error"]-web["mean_absolute_rgb_error"],
                                   max_root_motion_error_mm=app["max_root_motion_error_mm"]-web["max_root_motion_error_mm"],
                                   median_rest_scale=app["median_rest_scale"]-web["median_rest_scale"]))
    if extended:
        result["scope"] += " Includes jaw X separation, welded connectivity, pinhole projection and sampled cue visibility."
        result["app_minus_web"].update(
            max_projection_error_px=app["max_projection_error_px"]-web["max_projection_error_px"],
            visible_cue_occurrences=app["visible_cue_occurrences"]-web["visible_cue_occurrences"],
            lost_visible_cue_occurrences=app["lost_visible_cue_occurrences"]-web["lost_visible_cue_occurrences"],
            gained_visible_cue_occurrences=app["gained_visible_cue_occurrences"]-web["gained_visible_cue_occurrences"],
            cue_loss_reasons={k: app["cue_loss_reasons"][k]-web["cue_loss_reasons"][k] for k in web["cue_loss_reasons"]},
            min_jaw_gap_mm=app["min_jaw_gap_mm"]-web["min_jaw_gap_mm"],
            component_counts={n: app["component_counts"][n]-web["component_counts"][n] for n in web["component_counts"]},
            boundary_counts={n: app["boundary_counts"][n]-web["boundary_counts"][n] for n in web["boundary_counts"]})
    if surface_gap:
        result["scope"] += " Surface-gap samples upper-bound distance at the sampled times."
        result["app_minus_web"]["sampled_surface_gap_mm"] = {
            n: app["sampled_surface_gap_mm"][n]-web["sampled_surface_gap_mm"][n]
            for n in web["sampled_surface_gap_mm"]}
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("web-receipt", "web-glb", "app-receipt", "app-glb", "app-bundle", "cloud-receipt"):
        p.add_argument("--"+name, required=True, type=Path)
    p.add_argument("--plan-as-of", required=True)
    p.add_argument("--extended", action="store_true", help="Include jaw separation, connectivity, projection and cue visibility")
    p.add_argument("--surface-gap", action="store_true", help="Include sampled spool–jaw surface distances")
    a = p.parse_args()
    if any(p.stat().st_size > MAX_BYTES for p in (a.web_glb, a.app_glb)):
        p.error("Candidate exceeds local size limit")
    result = compare(json.loads(a.web_receipt.read_text()), a.web_glb.read_bytes(),
                     json.loads(a.app_receipt.read_text()), a.app_glb.read_bytes(),
                     json.loads(a.app_bundle.read_text()), a.cloud_receipt.read_bytes(), a.plan_as_of, a.extended,
                     a.surface_gap)
    print(json.dumps(result, indent=2, allow_nan=False))
