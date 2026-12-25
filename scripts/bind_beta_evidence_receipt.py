"""Check a private, manually transcribed receipt against a local evidence packet."""
import argparse
from decimal import Decimal, InvalidOperation
import json
from pathlib import Path
import re


def amount(value):
    if value is None or isinstance(value, bool):
        raise ValueError("Missing numeric amount")
    try:
        result = Decimal(str(value))
    except InvalidOperation as exc:
        raise ValueError("Invalid numeric amount") from exc
    if not result.is_finite() or result < 0:
        raise ValueError("Expected finite nonnegative amount")
    return result


def sha(value):
    if not isinstance(value, str) or not re.fullmatch(r"[0-9a-f]{64}", value):
        raise ValueError("Expected lowercase SHA-256")
    return value


def bind(packet, receipt, expected_input_sha256, track):
    schemas = {"web": {"daedalus.web_motion_evidence.v1", "daedalus.web_occlusion_evidence.v1"},
               "app": {"daedalus.app_return_evidence.v1"}}
    if track not in schemas or packet.get("schema") not in schemas[track]:
        raise ValueError("Packet track mismatch")
    if receipt.get("schema") != "daedalus.beta_run_receipt.v1":
        raise ValueError("Unsupported receipt schema")
    if receipt.get("track") != track:
        raise ValueError("Receipt track mismatch")
    if not isinstance(receipt.get("run_id"), str) or not receipt["run_id"].strip():
        raise ValueError("Missing run ID")
    if sha(receipt.get("input_sha256")) != sha(expected_input_sha256):
        raise ValueError("Input hash mismatch")
    if packet.get("schema") == "daedalus.web_occlusion_evidence.v1":
        if sha(packet.get("input_sha256")) != sha(expected_input_sha256):
            raise ValueError("Packet input hash mismatch")
    if sha(receipt.get("output_sha256")) != sha(packet.get("supplied_sha256")):
        raise ValueError("Output hash mismatch")
    if packet["schema"] == "daedalus.web_motion_evidence.v1":
        from scripts.prepare_complex_workcell_motion import SHA

        if sha(packet.get("source_motion_sha256")) != expected_input_sha256:
            raise ValueError("Motion source hash mismatch")
        if sha(packet.get("source_geometry_sha256")) != SHA:
            raise ValueError("Motion geometry hash mismatch")
        capture = packet.get("capture")
        if capture is not None:
            if not isinstance(capture, dict):
                raise ValueError("Invalid capture")
            if (sha(capture.get("source_sha256")) != expected_input_sha256
                    or sha(capture.get("supplied_sha256")) != packet["supplied_sha256"]):
                raise ValueError("Capture source or output hash mismatch")
        adaptive = packet.get("adaptive_clearance")
        if adaptive is not None:
            if not isinstance(adaptive, dict):
                raise ValueError("Invalid adaptive_clearance")
            if (sha(adaptive.get("source_sha256")) != expected_input_sha256
                    or sha(adaptive.get("supplied_sha256")) != packet["supplied_sha256"]):
                raise ValueError("Adaptive clearance source or output hash mismatch")
        static_sweep = packet.get("static_sweep")
        if static_sweep is not None:
            if not isinstance(static_sweep, dict):
                raise ValueError("Invalid static_sweep")
            if (sha(static_sweep.get("source_sha256")) != expected_input_sha256
                    or sha(static_sweep.get("supplied_sha256")) != packet["supplied_sha256"]):
                raise ValueError("Static sweep source or output hash mismatch")
        clearance = packet.get("static_clearance")
        if clearance is not None:
            if not isinstance(clearance, dict):
                raise ValueError("Invalid static_clearance")
            if (sha(clearance.get("source_sha256")) != expected_input_sha256
                    or sha(clearance.get("supplied_sha256")) != packet["supplied_sha256"]):
                raise ValueError("Static clearance source or output hash mismatch")
        sweep = packet.get("pin_pair_sweep")
        if sweep is not None:
            if not isinstance(sweep, dict):
                raise ValueError("Invalid pin_pair_sweep")
            if (sha(sweep.get("source_sha256")) != expected_input_sha256
                    or sha(sweep.get("supplied_sha256")) != packet["supplied_sha256"]):
                raise ValueError("Pin pair sweep source or output hash mismatch")
        joint = packet.get("joint_visibility")
        if joint is not None:
            if not isinstance(joint, dict):
                raise ValueError("Invalid joint_visibility")
            if (sha(joint.get("source_sha256")) != expected_input_sha256
                    or sha(joint.get("supplied_sha256")) != packet["supplied_sha256"]):
                raise ValueError("Joint visibility source or output hash mismatch")
        visibility = packet.get("lift_visibility")
        if visibility is not None:
            if not isinstance(visibility, dict):
                raise ValueError("Invalid lift_visibility")
            if (sha(visibility.get("source_sha256")) != expected_input_sha256
                    or sha(visibility.get("candidate_sha256")) != packet["supplied_sha256"]):
                raise ValueError("Lift visibility source or output hash mismatch")
    if packet["schema"] in {"daedalus.app_return_evidence.v1", "daedalus.web_occlusion_evidence.v1"}:
        measurement = packet.get("measurement")
        if not isinstance(measurement, dict):
            raise ValueError("Missing source-bound measurement")
        for field in ("measurement", "screen_clearance", "screen_sweep", "connectivity",
                      "temporal_visibility", "scene_bounds", "texture_registration", "surface_topology", "boundary_registration", "resource_profile", "texture_pyramid", "texture_attribution"):
            value = packet.get(field)
            if value is None:
                continue
            if not isinstance(value, dict):
                raise ValueError("Invalid " + field)
            if value.get("status") in {"unresolved", "review_incomplete"}:
                continue
            if (sha(value.get("source_sha256")) != expected_input_sha256
                    or sha(value.get("supplied_sha256")) != packet["supplied_sha256"]):
                raise ValueError(field + " source or output hash mismatch")
    blockers = []
    unresolved = {"unresolved", "review_incomplete"}
    if isinstance(packet.get("measurement"), dict) and packet["measurement"].get("status") in unresolved:
        blockers.append("local_measurement_unresolved")
    for field in ("screen_clearance", "screen_sweep", "connectivity", "temporal_visibility",
                  "scene_bounds", "texture_registration", "lift_visibility", "surface_topology",
                  "boundary_registration", "resource_profile", "capture", "joint_visibility", "texture_pyramid", "texture_attribution"):
        value = packet.get(field)
        if isinstance(value, dict) and value.get("status") in unresolved:
            blockers.append("local_" + field + "_unresolved")
    if isinstance(packet.get("pin_pair_sweep"), dict) and packet["pin_pair_sweep"].get("status") != "bounded":
        blockers.append("local_pin_pair_sweep_unresolved")
    if isinstance(packet.get("static_clearance"), dict) and packet["static_clearance"].get("status") != "measured":
        blockers.append("local_static_clearance_unresolved")
    if isinstance(packet.get("static_sweep"), dict) and packet["static_sweep"].get("status") != "bounded":
        blockers.append("local_static_sweep_unresolved")
    if isinstance(packet.get("adaptive_clearance"), dict) and packet["adaptive_clearance"].get("status") != "measured":
        blockers.append("local_adaptive_clearance_unresolved")
    if receipt.get("status") != "completed":
        blockers.append("completion_unverified")
    for field in ("build", "preset", "receipt_reference"):
        if not isinstance(receipt.get(field), str) or not receipt[field].strip():
            blockers.append("missing_" + field)
    elapsed = amount(receipt.get("elapsed_seconds"))
    quote = amount(receipt.get("quoted_credits"))
    debit = amount(receipt.get("posted_debit"))
    if debit > quote:
        blockers.append("debit_exceeds_quote")
    return dict(schema="daedalus.beta_evidence_binding.v1", track=track,
                run_id=receipt["run_id"], input_sha256=expected_input_sha256,
                output_sha256=packet["supplied_sha256"], elapsed_seconds=str(elapsed),
                quoted_credits=str(quote), posted_debit=str(debit),
                status="review_required" if blockers else "fields_match",
                blockers=blockers, receipt_authenticity_verified=False,
                spending_authorized=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("packet", type=Path)
    parser.add_argument("receipt", type=Path, help="Private local receipt JSON")
    parser.add_argument("--input-sha256", required=True)
    parser.add_argument("--track", choices=("web", "app"), required=True)
    args = parser.parse_args()
    print(json.dumps(bind(json.loads(args.packet.read_text()), json.loads(args.receipt.read_text()),
                          args.input_sha256, args.track), indent=2))
