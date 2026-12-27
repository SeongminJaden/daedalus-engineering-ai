"""Prepare one local clearance-sign finding from a receipt-bound tilt review."""
import argparse
import json
import math
from pathlib import Path

from scripts import screen_beta_bushing_axis_tilt as study


def finding(review, receipt, margin_um):
    if (isinstance(margin_um, bool) or not isinstance(margin_um, (float, int))
            or not math.isfinite(margin_um) or margin_um <= 0):
        raise ValueError("Expected a positive finite clearance margin in micrometres")
    track = review.get("track")
    if track == "app" and review.get("status") != "declared_bound":
        return dict(status="review_required", draft=None)
    if (track not in ("web", "app") or receipt.get("track") != track
            or receipt.get("schema") != "daedalus.beta_run_receipt.v1"
            or receipt.get("status") != "completed" or review.get("run_id") != receipt.get("run_id")):
        raise ValueError("Review and receipt mismatch")
    m = review["measurement"]
    # APP measures a checked static view of the animated source and return.
    if track == "web" and (m["source_sha256"] != receipt.get("input_sha256")
                           or m["output_sha256"] != receipt.get("output_sha256")):
        raise ValueError("Measurement identity mismatch")
    witnesses = []
    for row in m["rows"]:
        before, after = row["source"]["clearance_um"], row["returned"]["clearance_um"]
        if not all(math.isfinite(x) for x in (before, after)):
            raise ValueError("Nonfinite clearance")
        if before >= margin_um and after <= -margin_um:
            witnesses.append(row)
    if not witnesses:
        return dict(status="no_supported_loss", draft=None)
    row = max(witnesses, key=lambda r: r["source"]["clearance_um"]-r["returned"]["clearance_um"])
    body = (
        f"# Sampled tilted-gauge clearance loss in {track.upper()}\n\n"
        f"Declared run: {receipt['run_id']} · build: {receipt['build']} · preset: {receipt['preset']}\n"
        f"Input SHA-256: {receipt['input_sha256']}\n"
        f"Output SHA-256: {receipt['output_sha256']}\n"
        f"Settings SHA-256: {receipt['settings_sha256']}\n\n"
        f"At {row['tilt_deg']:g}° tilt and {row['azimuth_deg']:g}° azimuth, "
        f"the source clearance is {row['source']['clearance_um']:.6g} µm and "
        f"the returned clearance is {row['returned']['clearance_um']:.6g} µm. "
        f"The local screen requires {margin_um:g} µm on each side of zero.\n\n"
        f"Reproduce by verifying the input and return hashes, running the recorded preset, "
        f"and comparing the named bushing's minimum radial distance to the same infinite gauge axis. "
        f"Inspect the retained face and axis witnesses. The result suggests a change in the modeled "
        f"clearance sign at this pose. Finite insertion, contact forces and the cause remain unverified.\n"
    )
    return dict(status="manual_draft", draft=body, witness=row, submitted=False,
                authenticity_verified=False)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    group = p.add_mutually_exclusive_group(required=True)
    group.add_argument("--web", nargs=2, type=Path, metavar=("RECEIPT", "RETURN"))
    group.add_argument("--app", nargs=4, type=Path, metavar=("BUNDLE", "RECEIPT", "CLOUD", "RETURN"))
    p.add_argument("--plan-as-of")
    p.add_argument("--margin-um", type=float, required=True)
    args = p.parse_args()
    if args.web:
        r, c = args.web
        receipt = json.loads(r.read_bytes())
        result = study.web_review(receipt, c.read_bytes())
    else:
        if not args.plan_as_of:
            p.error("APP requires --plan-as-of")
        b, r, cloud, c = args.app
        receipt = json.loads(r.read_bytes())
        result = study.app_review(json.loads(b.read_bytes()), receipt, cloud.read_bytes(),
                                  c.read_bytes(), args.plan_as_of)
    print(json.dumps(finding(result, receipt, args.margin_um), indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
