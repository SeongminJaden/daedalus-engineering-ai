"""Bind a declared WEB motion receipt to the local quality gates."""
import argparse
import json
from pathlib import Path

from scripts.review_workcell_motion_receipt import MAX_BYTES, bind, sha
from scripts.review_workcell_motion_camera_quality import audit
from scripts.prepare_complex_workcell_motion import build


def review(receipt, candidate):
    if receipt.get("track") != "WEB":
        raise ValueError("WEB receipt required")
    bind(receipt, candidate)
    quality = audit(candidate)
    if quality["source_sha256"] != receipt["source_sha256"] or quality["candidate_sha256"] != receipt["output_sha256"]:
        raise ValueError("Quality evidence identity mismatch")
    return dict(schema="daedalus.web_workcell_quality_receipt.v1", track="WEB",
                run_id=receipt["run_id"], build=receipt["build"],
                settings_sha256=receipt["settings_sha256"], source_sha256=receipt["source_sha256"],
                output_sha256=receipt["output_sha256"], quality=quality,
                service_provenance_verified=False,
                scope="Declared receipt fields and local quality checks only. "
                      "No service execution, billing or physical performance is authenticated.")


def synthetic_receipt(source, candidate):
    return dict(schema="daedalus.workcell_motion_receipt.v1", track="WEB", status="completed",
                source_sha256=sha(source), output_sha256=sha(candidate),
                settings_sha256=sha(b"synthetic quality receipt control"),
                run_id="synthetic-quality-control", build="synthetic control")


def control():
    source, frozen = build()
    return dict(synthetic=True, review=review(synthetic_receipt(source, frozen), frozen))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("receipt", type=Path, nargs="?")
    p.add_argument("candidate", type=Path, nargs="?")
    args = p.parse_args()
    if bool(args.receipt) != bool(args.candidate):
        p.error("Provide both receipt and candidate")
    if args.candidate and args.candidate.stat().st_size > MAX_BYTES:
        p.error("Candidate exceeds local size limit")
    result = review(json.loads(args.receipt.read_bytes()), args.candidate.read_bytes()) if args.receipt else control()
    print(json.dumps(result, indent=2, allow_nan=False))
