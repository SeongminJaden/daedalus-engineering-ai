"""Bind private GPU samples to a pinned synthetic source residency scenario."""
import argparse
import hashlib
import json
from pathlib import Path

from scripts.summarize_app_gpu_samples import summarize
from scripts.plan_app_residency_controls import REPORT, REPORT_SHA


def compare(record, copies):
    if type(copies) is not int or copies not in (1, 2):
        raise ValueError("Specify one or two modeled copies")
    summary = summarize(record)
    raw = REPORT.read_bytes()
    if hashlib.sha256(raw).hexdigest() != REPORT_SHA:
        raise ValueError("Residency report digest mismatch")
    matches = [r for r in json.loads(raw)["rows"] if r["sha256"] == summary["source_sha256"]]
    if len(matches) != 1:
        raise ValueError("Source is not a unique pinned stress case")
    row, = matches
    modeled = row["single_scene_bytes"] if copies == 1 else row["two_independent_copies_bytes"]
    return dict(schema="daedalus.app_residency_sample_comparison.v1", source=row["name"],
                modeled_copies=copies, modeled_packed_and_mip_mib=modeled/1024**2,
                sample_summary=summary, status="manual_review_only",
                scope="The model and observed process/device memory have different scopes. "
                      "Their difference is not measured application overhead. Samples do not "
                      "establish true peak, APP identity, host eligibility or a verified run.")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("record", type=Path, help="Private sample record")
    p.add_argument("--copies", type=int, choices=(1, 2), required=True)
    args = p.parse_args()
    print(json.dumps(compare(json.loads(args.record.read_text()), args.copies), indent=2, allow_nan=False))
