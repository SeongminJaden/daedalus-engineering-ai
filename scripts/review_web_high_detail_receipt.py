"""Bind a declared WEB return to the high-detail workcell's local checks."""
import argparse
import json
import math
from pathlib import Path

from scripts.bind_beta_evidence_receipt import amount, sha as valid_sha
from scripts.check_complex_workcell_bore_resolution import PINS
from scripts.check_workcell_source_collision import collisions
from scripts.compare_complex_bore_return import compare as bore_compare
from scripts.compare_complex_camera_pair import compare as camera_compare, source_bytes
from scripts.compare_complex_workcell_connectivity import inspect_blob, compare_rows
from scripts.preflight_web_high_detail_workcell import sha

SOURCE = "complex-workcell-002.glb"
MAX_BYTES = 256 * 1024 * 1024


def bind(receipt, candidate):
    if len(candidate) > MAX_BYTES:
        raise ValueError("Candidate exceeds local size limit")
    if (receipt.get("schema") != "daedalus.beta_run_receipt.v1"
            or receipt.get("track") != "web" or receipt.get("status") != "completed"
            or valid_sha(receipt.get("input_sha256")) != PINS[SOURCE]
            or valid_sha(receipt.get("output_sha256")) != sha(candidate)):
        raise ValueError("Incomplete or mismatched WEB receipt")
    for key in ("run_id", "build", "preset", "receipt_reference"):
        if not isinstance(receipt.get(key), str) or not receipt[key].strip():
            raise ValueError(f"Missing {key}")
    valid_sha(receipt.get("settings_sha256"))
    quote, debit = (amount(receipt.get(k)) for k in ("quoted_credits", "posted_debit"))
    if debit > quote:
        raise ValueError("Posted debit exceeds quote; reconcile before review")
    amount(receipt.get("elapsed_seconds"))
    if collisions({SOURCE: candidate}):
        raise ValueError("Output matches the other pinned workcell source")
    return source_bytes(SOURCE)


def review(receipt, candidate, support_accel_xz=None, support_direction_xz=None):
    if support_accel_xz is not None:
        from scripts.screen_workcell_bushing_support import acceleration_vector
        support_accel_xz = acceleration_vector(support_accel_xz)
    if support_direction_xz is not None:
        from scripts.screen_workcell_bushing_support import acceleration_direction
        support_direction_xz = acceleration_direction(support_direction_xz)
    source = bind(receipt, candidate)
    bore = bore_compare(candidate, SOURCE)
    topology = compare_rows(inspect_blob(source), inspect_blob(candidate))
    fit_witnesses = [dict(node=row["node"], **sample) for row in bore["rows"]
                     for sample in row["samples"] if sample["fit_decision_changed"]]
    try:
        camera = camera_compare(SOURCE, candidate)
        rows = camera["rows"]
        transitions = {}
        for row in rows:
            for key, value in row["transitions"].items():
                transitions[key] = transitions.get(key, 0) + value
        worst = max((r for r in rows if r["max_paired_visible_depth_error_mm"] is not None),
                    key=lambda r: r["max_paired_visible_depth_error_mm"], default=None)
        camera_summary = dict(status="sampled", rows=len(rows), samples=rows, transitions=transitions,
                              worst_depth_site=({k: worst[k] for k in
                                  ("node", "view", "max_paired_visible_depth_error_mm")} if worst else None),
                              max_paired_visible_depth_error_mm=max(
                                  (r["max_paired_visible_depth_error_mm"] for r in rows
                                   if r["max_paired_visible_depth_error_mm"] is not None), default=None))
    except (ValueError, KeyError) as exc:
        camera_summary = dict(status="unresolved", reason=str(exc))
    result = dict(schema="daedalus.web_high_detail_review.v1", track="web",
                run_id=receipt["run_id"], build=receipt["build"],
                source_sha256=sha(source), output_sha256=sha(candidate),
                settings_sha256=receipt["settings_sha256"],
                bore=dict(unresolved_nodes=bore["unresolved_nodes"],
                          changed_decisions=bore["changed_decisions"],
                          changed_fit_samples=fit_witnesses,
                          maximum_absolute_delta_um=bore["maximum_absolute_delta_um"]),
                topology=dict(missing_nodes=topology["missing_nodes"], added_nodes=topology["added_nodes"],
                              changed_surface_count=len(topology["changed_surface_nodes"]),
                              changed_bushing_topology=topology["changed_bushing_topology"]),
                camera=camera_summary, service_provenance_verified=False,
                scope="Declared receipt consistency and local sampled checks only. "
                      "Surface fingerprints can change under valid remeshing. "
                      "No service authenticity, billing or continuous fit is certified.")
    if support_accel_xz is not None or support_direction_xz is not None:
        from scripts.screen_workcell_bushing_support import compare as support_compare
        result["bushing_support"] = support_compare(candidate, accel_xz=support_accel_xz, direction_xz=support_direction_xz)
    return result


def draft_bore_issue(packet):
    """Prepare one local draft from a changed fit decision, without submitting it."""
    if packet.get("schema") != "daedalus.web_high_detail_review.v1" or packet.get("track") != "web":
        raise ValueError("Expected a WEB high-detail review")
    witnesses = packet["bore"]["changed_fit_samples"]
    if len(witnesses) != packet["bore"]["changed_decisions"]:
        raise ValueError("Incomplete fit witnesses")
    if not witnesses:
        return None
    w = min(witnesses, key=lambda r: (r["node"], r["offset_um"], r["heading_deg"]))
    if (w["source_um"] > 0) == (w["supplied_um"] > 0):
        raise ValueError("Witness does not change a fit decision")
    lines = ["# WEB high-detail workcell — local fit finding draft", "",
             f"Declared run: {packet['run_id']}", f"Declared build: {packet['build']}",
             f"Settings SHA-256: {packet['settings_sha256']}",
             f"Source SHA-256: {packet['source_sha256']}",
             f"Output SHA-256: {packet['output_sha256']}", "",
             f"At {w['node']}, offset {w['offset_um']} µm and heading {w['heading_deg']}°, "
             f"the sampled radial margin changes from {w['source_um']:.6f} to "
             f"{w['supplied_um']:.6f} µm.", "",
             "Verify the actual service receipt and settings, then repeat the fixed source-axis "
             "mid-plane check on the returned GLB. Attach the selected witness and a redacted "
             "capture after manual review. Other geometry and camera observations may have "
             "different causes. This draft does not establish service provenance."]
    return dict(schema="daedalus.web_high_detail_fit_draft.v1", status="local_draft",
                witness=w, markdown="\n".join(lines) + "\n", submission_authorized=False)


def draft_support_issue(packet, required_acceleration):
    """Draft only a lost quasi-static acceleration capability with valid contact."""
    if (packet.get("schema") != "daedalus.web_high_detail_review.v1" or packet.get("track") != "web"
            or isinstance(required_acceleration, bool) or not isinstance(required_acceleration, (int, float))
            or not math.isfinite(required_acceleration) or required_acceleration <= 0):
        raise ValueError("Expected WEB review and positive acceleration requirement")
    support = packet.get("bushing_support", {})
    if (support.get("source_sha256") != packet["source_sha256"]
            or support.get("candidate_sha256") != packet["output_sha256"]
            or "acceleration_direction_xz" not in support):
        raise ValueError("Bound directional support evidence required")
    from scripts.screen_workcell_bushing_support import lost_acceleration
    witness = lost_acceleration(support, required_acceleration)
    if witness is None:
        return None
    a, b = witness
    direction = support["acceleration_direction_xz"]
    lines = ["# WEB workcell — local support-envelope finding draft", "",
             f"Declared run: {packet['run_id']}", f"Declared build: {packet['build']}",
             f"Settings SHA-256: {packet['settings_sha256']}",
             f"Source SHA-256: {packet['source_sha256']}", f"Output SHA-256: {packet['output_sha256']}", "",
             f"At bushing-0-0 on bin-0, the source admits {required_acceleration:g} m/s² "
             f"along XZ direction {direction} under the quasi-static support-hull model. "
             f"The returned interval is {b['min_m_s2']:.6g} to {b['max_m_s2']} m/s².", "",
             "Verify the service receipt and preset, then inspect the bin seating and COM projection "
             "on the returned GLB. The screen assumes unlimited friction and does not measure "
             "contact pressure, fastening or transient stability. Confirm the finding manually "
             "and check existing reports before submitting."]
    return dict(schema="daedalus.web_support_envelope_draft.v1", status="local_draft",
                required_acceleration_m_s2=required_acceleration, source_interval=a, candidate_interval=b,
                markdown="\n".join(lines) + "\n", submission_authorized=False)


def control_candidate(shift=False):
    source = source_bytes(SOURCE)
    candidate = source
    if shift:
        from scripts.prepare_animated_slide import parse, encode
        doc, binary = parse(source)
        node, = [n for n in doc["nodes"] if n.get("name") == "bushing-0-0"]
        if any(k in node for k in ("matrix", "translation", "rotation", "scale", "children")):
            raise ValueError("Unexpected bushing transform")
        node["translation"] = [.000005, 0., 0.]
        candidate = encode(doc, binary)
    return source, candidate


def control(shift=False, support_accel_xz=None, support_direction_xz=None):
    source, candidate = control_candidate(shift)
    receipt = dict(schema="daedalus.beta_run_receipt.v1", track="web", status="completed",
                   input_sha256=sha(source), output_sha256=sha(candidate),
                   run_id="synthetic-control", build="synthetic", preset="synthetic",
                   receipt_reference="local-control", settings_sha256=sha(b"synthetic"),
                   quoted_credits=0, posted_debit=0, elapsed_seconds=0)
    return dict(synthetic=True, review=review(receipt, candidate, support_accel_xz, support_direction_xz))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("receipt", type=Path, nargs="?")
    parser.add_argument("candidate", type=Path, nargs="?")
    parser.add_argument("--control", choices=("identity", "shifted"))
    parser.add_argument("--draft-bore", action="store_true")
    parser.add_argument("--support-accel-xz", type=float, nargs=2, metavar=("AX", "AZ"),
                        help="Include quasi-static bushing support at horizontal acceleration in m/s²")
    parser.add_argument("--support-direction-xz", type=float, nargs=2, metavar=("DX", "DZ"),
                        help="Include the nonnegative acceleration interval along this direction")
    parser.add_argument("--draft-support-at", type=float, help="Draft one lost support capability at this acceleration in m/s²")
    args = parser.parse_args()
    if bool(args.receipt) != bool(args.candidate) or bool(args.control) == bool(args.receipt):
        parser.error("Provide a receipt and candidate, or --control")
    if args.candidate and args.candidate.stat().st_size > MAX_BYTES:
        parser.error("Candidate exceeds local size limit")
    if args.draft_support_at is not None and (args.support_direction_xz is None or args.draft_bore):
        parser.error("Support draft requires a direction and cannot be combined with a bore draft")
    result = control(args.control == "shifted", args.support_accel_xz, args.support_direction_xz) if args.control else review(
        json.loads(args.receipt.read_bytes()), args.candidate.read_bytes(), args.support_accel_xz, args.support_direction_xz)
    if args.draft_bore:
        result = draft_bore_issue(result["review"] if args.control else result)
    if args.draft_support_at is not None:
        result = draft_support_issue(result["review"] if args.control else result, args.draft_support_at)
    print(json.dumps(result, indent=2, allow_nan=False))
