"""Review a declared beta return for the textured label-roll source, offline."""
import argparse
import json
from pathlib import Path

from scripts.prepare_label_roll_texture_motion import SOURCE_SHA, build
from scripts.audit_label_roll_motion import compare as compare_motion
from scripts.review_label_roll_texture_motion import compare
from scripts.review_workcell_label_roll import MAX_BYTES, bind_receipt, bind_app_cloud, sha


def review(receipt, candidate, track, bundle=None, cloud_bytes=None, plan_as_of=None, visibility=False, mips=False,
           scale=False, jaw_clearance=False, connectivity=False, projection=False, surface_gap=False):
    bind_receipt(receipt, candidate, track, expected_input=SOURCE_SHA)
    result = dict(schema="daedalus.label_roll_texture_return.v1", track=track,
                  run_id=receipt["run_id"], build=receipt["build"],
                  preset=receipt["preset"], settings_sha256=receipt["settings_sha256"],
                  evidence_authenticity_verified=False, spending_authorized=False)
    if track == "app":
        if bundle is None or cloud_bytes is None or not plan_as_of:
            return dict(result, status="review_required", blockers=["missing_cloud_evidence"], review=None)
        plan = bind_app_cloud(receipt, bundle, cloud_bytes, plan_as_of)
        if plan["status"] != "declared_closed" or plan["blockers"]:
            return dict(result, status="review_required", blockers=plan["blockers"], review=None)
        result["cloud_receipt_sha256"] = sha(cloud_bytes)
    source = build()
    if sha(source) != SOURCE_SHA:
        raise ValueError("Changed textured reference")
    result = dict(result, status="declared_bound", review=compare(candidate),
                  motion=compare_motion(candidate, source=source))
    if visibility:
        from scripts.review_label_roll_texture_visibility import compare as compare_visibility
        result["visibility"] = compare_visibility(candidate)
    if mips:
        from scripts.review_label_roll_texture_mips import compare as compare_mips
        result["mips"] = compare_mips(candidate)
    if scale:
        from scripts.review_label_roll_scale import compare as compare_scale
        result["scale"] = compare_scale(candidate)
    if jaw_clearance:
        from scripts.review_label_roll_jaw_clearance import compare as compare_clearance
        result["jaw_clearance"] = compare_clearance(candidate)
    if connectivity:
        from scripts.review_label_roll_connectivity import compare as compare_connectivity
        result["connectivity"] = compare_connectivity(candidate)
    if projection:
        from scripts.review_label_roll_projection import compare as compare_projection
        result["projection"] = compare_projection(candidate)
    if surface_gap:
        from scripts.review_label_roll_surface_gap import compare as compare_surface_gap
        result["surface_gap"] = compare_surface_gap(candidate)
    return result


def pair(web_receipt, web_candidate, app_receipt, app_candidate, bundle, cloud_bytes, plan_as_of,
         visibility=False, mips=False, scale=False, jaw_clearance=False, connectivity=False, projection=False, surface_gap=False):
    web = review(web_receipt, web_candidate, "web", visibility=visibility, mips=mips, scale=scale, jaw_clearance=jaw_clearance, connectivity=connectivity, projection=projection, surface_gap=surface_gap)
    app = review(app_receipt, app_candidate, "app", bundle, cloud_bytes, plan_as_of, visibility, mips, scale, jaw_clearance, connectivity, projection, surface_gap)
    if web["run_id"] == app["run_id"]:
        raise ValueError("Distinct track run IDs required")
    for key in ("build", "preset", "settings_sha256"):
        if web[key] != app[key]:
            raise ValueError("Unmatched comparison setting: " + key)
    return dict(schema="daedalus.label_roll_texture_pair.v1", web=web, app=app,
                status="declared_pair" if app["status"] == "declared_bound" else "review_required",
                evidence_authenticity_verified=False, spending_authorized=False)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--track", choices=("web", "app"), required=True)
    p.add_argument("--receipt", type=Path, required=True)
    p.add_argument("--candidate", type=Path, required=True)
    p.add_argument("--app-bundle", type=Path)
    p.add_argument("--cloud-receipt", type=Path)
    p.add_argument("--plan-as-of")
    p.add_argument("--visibility", action="store_true")
    p.add_argument("--mips", action="store_true")
    p.add_argument("--scale", action="store_true")
    p.add_argument("--jaw-clearance", action="store_true")
    p.add_argument("--connectivity", action="store_true")
    p.add_argument("--projection", action="store_true")
    p.add_argument("--surface-gap", action="store_true")
    a = p.parse_args()
    if a.candidate.stat().st_size > MAX_BYTES:
        p.error("Candidate exceeds local size limit")
    out = review(json.loads(a.receipt.read_text()), a.candidate.read_bytes(), a.track,
                 json.loads(a.app_bundle.read_text()) if a.app_bundle else None,
                 a.cloud_receipt.read_bytes() if a.cloud_receipt else None, a.plan_as_of, a.visibility, a.mips,
                 a.scale, a.jaw_clearance, a.connectivity, a.projection, a.surface_gap)
    print(json.dumps(out, indent=2, allow_nan=False))
