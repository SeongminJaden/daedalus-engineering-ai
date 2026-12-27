"""Review a declared APP spring return and draft a lost-turn finding locally."""
import argparse
import json
from pathlib import Path

from scripts import audit_app_grating_spring as spring
from scripts.bind_beta_evidence_receipt import amount, sha
from scripts.review_app_planned_receipt import review as planned_review


def review(bundle, receipt, cloud_bytes, returned, plan_as_of):
    result = dict(schema="daedalus.app_grating_spring_review.v1", status="review_required",
                  blockers=[], measurement=None, evidence_authenticity_verified=False, spending_authorized=False)
    try:
        source_hash = spring.digest(spring.build())
        if (receipt.get("schema") != "daedalus.beta_run_receipt.v1" or receipt.get("track") != "app"
                or receipt.get("status") != "completed" or sha(receipt.get("input_sha256")) != source_hash
                or sha(receipt.get("output_sha256")) != spring.digest(returned)
                or sha(receipt.get("cloud_receipt_sha256")) != spring.digest(cloud_bytes)):
            raise ValueError("Receipt identity mismatch")
        for key in ("run_id", "build", "preset", "receipt_reference", "cloud_session_id", "cloud_run_id"):
            if not isinstance(receipt.get(key), str) or not receipt[key].strip():
                raise ValueError("Missing receipt identity")
        sha(receipt.get("settings_sha256"))
        if amount(receipt.get("posted_debit")) > amount(receipt.get("quoted_credits")):
            raise ValueError("Debit exceeds quote")
        amount(receipt.get("elapsed_seconds"))
        cloud = json.loads(cloud_bytes)
        if cloud.get("session_id") != receipt["cloud_session_id"] or cloud.get("run_id") != receipt["cloud_run_id"]:
            raise ValueError("Cloud identity mismatch")
        closure = planned_review(bundle, receipt["cloud_session_id"], cloud, plan_as_of)
        if closure["status"] != "declared_closed":
            result["blockers"].extend(closure["blockers"] or ["cloud_closure_unverified"])
            return result
        measurement = spring.measure(returned)
    except (ValueError, TypeError, KeyError, AttributeError, UnicodeError):
        result["blockers"].append("invalid_or_unresolved_evidence")
        return result
    result.update(status="declared_bound", run_id=receipt["run_id"], build=receipt["build"], preset=receipt["preset"],
                  source_sha256=source_hash, output_sha256=spring.digest(returned),
                  cloud_run_id=receipt["cloud_run_id"], cloud_receipt_sha256=receipt["cloud_receipt_sha256"],
                  settings_sha256=receipt["settings_sha256"], measurement=measurement)
    return result


def draft(checked):
    if checked.get("schema") != "daedalus.app_grating_spring_review.v1" or checked.get("status") != "declared_bound":
        return None
    m = checked["measurement"]
    turns = spring.dimensions()[0]
    # Only a loss of complete sections is a lost-turn witness. Other faults need their own review.
    if (not m["watertight"] or not m["winding_consistent"] or not (
            1 < m["positive_sections"] == m["negative_sections"] < turns)
            or any(m[k] is None or m[k] > 1e-6 for k in
                   ("max_pitch_error_m", "max_wire_diameter_error_m", "max_radial_width_error_m"))
            or m["max_radial_center_error_m"] is None
            or m["max_radial_center_error_m"] > spring.RADIAL_CENTER_TOL_M):
        return None
    return dict(schema="daedalus.app_grating_spring_issue_draft.v1", mechanism="missing_coil_sections",
                run_id=checked["run_id"], build=checked["build"], preset=checked["preset"],
                source_sha256=checked["source_sha256"], output_sha256=checked["output_sha256"],
                cloud_run_id=checked["cloud_run_id"], cloud_receipt_sha256=checked["cloud_receipt_sha256"],
                settings_sha256=checked["settings_sha256"], expected_sections_per_side=turns,
                observed_sections_per_side=m["positive_sections"],
                reproduction="Verify the actual receipt, build and preset, then repeat the fixed y=0 section "
                             "count on the source and return. Confirm the cause before reporting.",
                evidence_authenticity_verified=False, submitted=False)


def draft_pitch(checked):
    if checked.get("schema") != "daedalus.app_grating_spring_review.v1" or checked.get("status") != "declared_bound":
        return None
    m = checked["measurement"]
    turns, _, wire = spring.dimensions()
    if (not m["watertight"] or not m["winding_consistent"]
            or m["positive_sections"] != turns or m["negative_sections"] != turns
            or m["max_pitch_error_m"] is None or m["max_pitch_error_m"] <= 1e-6
            or m["max_wire_diameter_error_m"] is None or m["max_wire_diameter_error_m"] > 1e-6
            or m["max_radial_width_error_m"] is None or m["max_radial_width_error_m"] > 1e-6
            or m["max_radial_center_error_m"] is None
            or m["max_radial_center_error_m"] > spring.RADIAL_CENTER_TOL_M):
        return None
    return dict(schema="daedalus.app_grating_spring_issue_draft.v1", mechanism="pitch_change",
                run_id=checked["run_id"], build=checked["build"], preset=checked["preset"],
                source_sha256=checked["source_sha256"], output_sha256=checked["output_sha256"],
                cloud_run_id=checked["cloud_run_id"], cloud_receipt_sha256=checked["cloud_receipt_sha256"],
                settings_sha256=checked["settings_sha256"], expected_pitch_m=1.1*wire,
                observed_pitch_range_m=[m["min_pitch_m"], m["max_pitch_m"]],
                reproduction="Verify the actual receipt and repeat the y=0 section spacing measurement. "
                             "Confirm the cause before reporting.", evidence_authenticity_verified=False, submitted=False)


def draft_wire(checked):
    if checked.get("schema") != "daedalus.app_grating_spring_review.v1" or checked.get("status") != "declared_bound":
        return None
    m = checked["measurement"]
    turns, _, wire = spring.dimensions()
    if (not m["watertight"] or not m["winding_consistent"]
            or m["positive_sections"] != turns or m["negative_sections"] != turns
            or m["max_pitch_error_m"] is None or m["max_pitch_error_m"] > 1e-6
            or m["max_wire_diameter_error_m"] is None or m["max_wire_diameter_error_m"] <= 1e-6
            or m["max_radial_center_error_m"] is None
            or m["max_radial_center_error_m"] > spring.RADIAL_CENTER_TOL_M):
        return None
    return dict(schema="daedalus.app_grating_spring_issue_draft.v1", mechanism="axial_wire_diameter_change",
                run_id=checked["run_id"], build=checked["build"], preset=checked["preset"],
                source_sha256=checked["source_sha256"], output_sha256=checked["output_sha256"],
                cloud_run_id=checked["cloud_run_id"], cloud_receipt_sha256=checked["cloud_receipt_sha256"],
                settings_sha256=checked["settings_sha256"], nominal_wire_diameter_m=wire,
                observed_axial_diameter_range_m=[m["min_wire_diameter_m"], m["max_wire_diameter_m"]],
                reproduction="Verify the actual receipt and compare axial section diameters against the source. "
                             "The section measurement approximates wire diameter. Confirm the cause before reporting.",
                evidence_authenticity_verified=False, submitted=False)


def draft_radial(checked):
    if checked.get("schema") != "daedalus.app_grating_spring_review.v1" or checked.get("status") != "declared_bound":
        return None
    m = checked["measurement"]
    turns, _, wire = spring.dimensions()
    if (not m["watertight"] or not m["winding_consistent"]
            or m["positive_sections"] != turns or m["negative_sections"] != turns
            or any(m[k] is None or m[k] > 1e-6 for k in ("max_pitch_error_m", "max_wire_diameter_error_m"))
            or m["max_radial_width_error_m"] is None or m["max_radial_width_error_m"] <= 1e-6
            or m["max_radial_center_error_m"] is None
            or m["max_radial_center_error_m"] > spring.RADIAL_CENTER_TOL_M):
        return None
    return dict(schema="daedalus.app_grating_spring_issue_draft.v1", mechanism="radial_section_width_change",
                run_id=checked["run_id"], build=checked["build"], preset=checked["preset"],
                source_sha256=checked["source_sha256"], output_sha256=checked["output_sha256"],
                cloud_run_id=checked["cloud_run_id"], cloud_receipt_sha256=checked["cloud_receipt_sha256"],
                settings_sha256=checked["settings_sha256"], nominal_wire_diameter_m=wire,
                observed_radial_width_range_m=[m["min_radial_width_m"], m["max_radial_width_m"]],
                reproduction="Verify the actual receipt and repeat fixed-plane radial and axial section widths. "
                             "Confirm geometry and cause before reporting.",
                evidence_authenticity_verified=False, submitted=False)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("bundle", type=Path)
    p.add_argument("receipt", type=Path)
    p.add_argument("cloud", type=Path)
    p.add_argument("returned", type=Path)
    p.add_argument("--plan-as-of", required=True)
    drafts = p.add_mutually_exclusive_group()
    drafts.add_argument("--draft-issue", action="store_true")
    drafts.add_argument("--draft-pitch", action="store_true")
    drafts.add_argument("--draft-wire", action="store_true")
    drafts.add_argument("--draft-radial", action="store_true")
    a = p.parse_args()
    if a.returned.stat().st_size > 256*1024*1024:
        p.error("Return exceeds local size limit")
    result = review(json.loads(a.bundle.read_bytes()), json.loads(a.receipt.read_bytes()), a.cloud.read_bytes(),
                    a.returned.read_bytes(), a.plan_as_of)
    output = (draft(result) if a.draft_issue else draft_pitch(result) if a.draft_pitch
              else draft_wire(result) if a.draft_wire else draft_radial(result) if a.draft_radial else result)
    print(json.dumps(output, indent=2, allow_nan=False))
