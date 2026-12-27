"""Prepare a local manual finding from a receipt-bound normal review.

This tool never uploads or submits. The threshold is an analyst screening
threshold and does not represent a GRENETA specification.
"""
import argparse
import json
import math
from pathlib import Path

from scripts import review_beta_normal_hierarchy as review
from scripts.bind_beta_evidence_receipt import sha


def draft(result, receipt, threshold_deg):
    if isinstance(threshold_deg, bool) or not isinstance(threshold_deg, (float, int)):
        raise ValueError("Expected a numeric angular threshold")
    if not math.isfinite(threshold_deg) or not 0 < threshold_deg < 180:
        raise ValueError("Threshold must be between 0 and 180 degrees")
    track = result.get("track")
    if track == "app" and result.get("status") != "declared_bound":
        return dict(status="review_required", draft=None)
    if (track not in ("web", "app") or receipt.get("track") != track
            or receipt.get("schema") != "daedalus.beta_run_receipt.v1"
            or receipt.get("status") != "completed"
            or not result.get("run_id") or result["run_id"] != receipt.get("run_id")
            or sha(result.get("source_sha256")) != sha(receipt.get("input_sha256"))
            or sha(result.get("output_sha256")) != sha(receipt.get("output_sha256"))):
        raise ValueError("Review and receipt do not match")
    m = result.get("measurement") or {}
    rows = m.get("rows", [])
    if m.get("status") != "sampled" or not rows or m.get("matched") != len(rows) or m.get("samples") != len(rows):
        return dict(status="insufficient_coverage", draft=None)
    for row in rows:
        angle = row.get("normal_angle_deg")
        distance = row.get("distance_mm")
        if (not isinstance(angle, (float, int)) or not math.isfinite(angle) or not 0 <= angle <= 180
                or not isinstance(distance, (float, int)) or not math.isfinite(distance)
                or not 0 <= distance <= m["distance_cap_mm"]):
            raise ValueError("Invalid sampled evidence")
    worst = max(rows, key=lambda row: row["normal_angle_deg"])
    if worst["normal_angle_deg"] <= threshold_deg:
        return dict(status="below_screening_threshold", draft=None)
    for key in ("build", "preset"):
        if not isinstance(receipt.get(key), str) or not receipt[key].strip():
            raise ValueError("Missing build or preset")
    settings = sha(receipt.get("settings_sha256"))
    body = (
        f"# Sampled surface-normal deviation in {track.upper()}\n\n"
        f"Run {result['run_id']} · build {receipt['build']} · preset {receipt['preset']}\n\n"
        f"Input SHA-256: {result['source_sha256']}\n"
        f"Output SHA-256: {result['output_sha256']}\n"
        f"Settings SHA-256: {settings}\n\n"
        f"Reproduce with the attached synthetic input and the recorded preset. "
        f"Compare explicit world-space normals at the nearest returned surface to each sampled source face.\n\n"
        f"Observed: {worst['normal_angle_deg']:.6g}° maximum across {len(rows)} matched samples. "
        f"Source face {worst['source_face']}, returned face {worst['candidate_face']}, "
        f"surface distance {worst['distance_mm']:.6g} mm. "
        f"The local screening threshold is {threshold_deg:g}° and the matching cap is "
        f"{m['distance_cap_mm']:g} mm.\n\n"
        "Expected: preserve the intended surface shading within an agreed tolerance. "
        "A normal discrepancy can change rendered shading used in perception tests. "
        "The cause and downstream task impact have not been established. "
        "Confirm the build, reproduction steps and screenshots before submitting.\n"
    )
    return dict(status="manual_draft", draft=body, submitted=False, authenticity_verified=False)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    group = p.add_mutually_exclusive_group(required=True)
    group.add_argument("--web", nargs=2, type=Path, metavar=("RECEIPT", "RETURN"))
    group.add_argument("--app", nargs=4, type=Path, metavar=("BUNDLE", "RECEIPT", "CLOUD", "RETURN"))
    p.add_argument("--plan-as-of")
    p.add_argument("--threshold-deg", required=True, type=float)
    args = p.parse_args()
    paths = args.web or args.app
    if paths[-1].stat().st_size > review.MAX_BYTES:
        p.error("Return exceeds local size limit")
    if args.web:
        receipt = json.loads(args.web[0].read_bytes())
        result = review.review_web(receipt, args.web[1].read_bytes())
    else:
        if not args.plan_as_of:
            p.error("APP requires --plan-as-of")
        bundle, r, cloud, returned = args.app
        receipt = json.loads(r.read_bytes())
        result = review.review_app(json.loads(bundle.read_bytes()), receipt, cloud.read_bytes(),
                                   returned.read_bytes(), args.plan_as_of)
    print(json.dumps(draft(result, receipt, args.threshold_deg), indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
