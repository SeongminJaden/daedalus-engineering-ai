"""Bind a declared WEB return to the high-detail workcell's local checks."""
import argparse
import json
from pathlib import Path

from scripts.bind_beta_evidence_receipt import amount, sha as valid_sha
from scripts.check_complex_workcell_bore_resolution import PINS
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
    return source_bytes(SOURCE)


def review(receipt, candidate):
    source = bind(receipt, candidate)
    bore = bore_compare(candidate, SOURCE)
    topology = compare_rows(inspect_blob(source), inspect_blob(candidate))
    try:
        camera = camera_compare(SOURCE, candidate)
        rows = camera["rows"]
        transitions = {}
        for row in rows:
            for key, value in row["transitions"].items():
                transitions[key] = transitions.get(key, 0) + value
        camera_summary = dict(status="sampled", rows=len(rows), transitions=transitions,
                              max_paired_visible_depth_error_mm=max(
                                  (r["max_paired_visible_depth_error_mm"] for r in rows
                                   if r["max_paired_visible_depth_error_mm"] is not None), default=None))
    except (ValueError, KeyError) as exc:
        camera_summary = dict(status="unresolved", reason=str(exc))
    return dict(schema="daedalus.web_high_detail_review.v1", track="web",
                run_id=receipt["run_id"], build=receipt["build"],
                source_sha256=sha(source), output_sha256=sha(candidate),
                settings_sha256=receipt["settings_sha256"],
                bore=dict(unresolved_nodes=bore["unresolved_nodes"],
                          changed_decisions=bore["changed_decisions"],
                          maximum_absolute_delta_um=bore["maximum_absolute_delta_um"]),
                topology=dict(missing_nodes=topology["missing_nodes"], added_nodes=topology["added_nodes"],
                              changed_surface_count=len(topology["changed_surface_nodes"]),
                              changed_bushing_topology=topology["changed_bushing_topology"]),
                camera=camera_summary, service_provenance_verified=False,
                scope="Declared receipt consistency and local sampled checks only. "
                      "Surface fingerprints can change under valid remeshing. "
                      "No service authenticity, billing or continuous fit is certified.")


def control(shift=False):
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
    receipt = dict(schema="daedalus.beta_run_receipt.v1", track="web", status="completed",
                   input_sha256=sha(source), output_sha256=sha(candidate),
                   run_id="synthetic-control", build="synthetic", preset="synthetic",
                   receipt_reference="local-control", settings_sha256=sha(b"synthetic"),
                   quoted_credits=0, posted_debit=0, elapsed_seconds=0)
    return dict(synthetic=True, review=review(receipt, candidate))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("receipt", type=Path, nargs="?")
    parser.add_argument("candidate", type=Path, nargs="?")
    parser.add_argument("--control", choices=("identity", "shifted"))
    args = parser.parse_args()
    if bool(args.receipt) != bool(args.candidate) or bool(args.control) == bool(args.receipt):
        parser.error("Provide a receipt and candidate, or --control")
    if args.candidate and args.candidate.stat().st_size > MAX_BYTES:
        parser.error("Candidate exceeds local size limit")
    result = control(args.control == "shifted") if args.control else review(
        json.loads(args.receipt.read_bytes()), args.candidate.read_bytes())
    print(json.dumps(result, indent=2, allow_nan=False))
