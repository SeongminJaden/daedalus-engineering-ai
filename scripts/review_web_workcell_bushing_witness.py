"""Resolve a declared WEB animated return to a sampled bushing clearance witness."""
import argparse
import json
from pathlib import Path

from scripts.prepare_complex_workcell_motion import build
from scripts.review_workcell_motion_receipt import MAX_BYTES, bind, sha
from scripts.screen_complex_bushing_quantization import quantize
from scripts.workcell_bushing_witness import measure_bound


def review(receipt, candidate):
    if receipt.get("track") != "WEB":
        raise ValueError("WEB receipt required")
    source = bind(receipt, candidate)
    witness = measure_bound(source, candidate)
    return dict(schema="daedalus.web_workcell_bushing_witness.v1", track="WEB",
                run_id=receipt["run_id"], build=receipt["build"], settings_sha256=receipt["settings_sha256"],
                source_sha256=receipt["source_sha256"], output_sha256=sha(candidate),
                **witness, service_provenance_verified=False)


def control():
    from scripts.review_web_workcell_quality_receipt import synthetic_receipt
    source, _ = build()
    candidate, _ = quantize(source, 12)
    return dict(synthetic=True, review=review(synthetic_receipt(source, candidate), candidate))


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
