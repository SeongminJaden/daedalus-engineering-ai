"""Validate manual APP completion evidence before unlocking offline control plans."""
import argparse
import json
from pathlib import Path

from scripts.bind_beta_evidence_receipt import bind


def contradicted(measurement):
    """Reject explicit local screen failures despite a manual pass declaration."""
    if measurement.get("passes_section_screen") is False:
        return True
    if measurement.get("status") in {"unresolved", "review_incomplete", "review_count", "outside_screen"}:
        return True
    sections = measurement.get("sections")
    if sections is not None:
        if not isinstance(sections, list) or not sections:
            return True
        return any(not isinstance(row, dict) or contradicted(row) for row in sections)
    return False


def completion(record):
    if (record.get("manual_receipt_verified") is not True
            or record.get("billing_final_verified") is not True
            or record.get("control_pass_verified") is not True
            or not isinstance(record.get("verification_reference"), str)
            or not record["verification_reference"].strip()):
        raise ValueError("Manual receipt, control pass and final billing verification required")
    packet, receipt = record["packet"], record["receipt"]
    measurement = packet.get("measurement", {})
    if (not isinstance(measurement, dict)
            or measurement.get("source_sha256") != record.get("input_sha256")
            or measurement.get("supplied_sha256") != packet.get("supplied_sha256")):
        raise ValueError("APP measurement source or output mismatch")
    if contradicted(measurement):
        raise ValueError("APP measurement failed the local screen")
    result = bind(packet, receipt, record["input_sha256"], "app")
    if result["status"] != "fields_match":
        raise ValueError("APP evidence binding requires review")
    return result["input_sha256"]


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("record", type=Path, help="Private local completion evidence")
    args = p.parse_args()
    print(completion(json.loads(args.record.read_text())))
