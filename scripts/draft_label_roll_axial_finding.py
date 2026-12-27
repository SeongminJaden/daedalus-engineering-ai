"""Prepare one local finding for a receipt-bound label-roll axial margin change."""
import argparse
import json
from pathlib import Path

from scripts import review_workcell_label_roll as reviewer

SCREEN_UM = 1.0


def finding(bound):
    """Select the midplane blind spot only when both margins clear the screen."""
    review = bound.get("review")
    if not review or "axial" not in review:
        return dict(status="withheld", reason="bound_axial_review_unavailable")
    axial = review["axial"]
    a, b = axial["source"], axial["candidate"]
    if a["status"] != "bounded" or b["status"] != "bounded":
        return dict(status="withheld", reason="axial_bound_unresolved")
    mid = review["candidate"].get("margin_um")
    if (mid is None or a["radial_surface_margin_um"] <= SCREEN_UM or
            b["radial_surface_margin_um"] >= -SCREEN_UM or mid <= SCREEN_UM):
        return dict(status="no_qualified_witness", reason="midplane_blind_spot_not_established")
    evidence = dict(source_sha256=review["source_sha256"], candidate_sha256=review["candidate_sha256"],
                    source_axial_um=a["radial_surface_margin_um"],
                    candidate_axial_um=b["radial_surface_margin_um"],
                    candidate_midplane_um=mid, limiting_y_m=b["limiting_y_m"], screen_um=SCREEN_UM)
    return dict(status="draft_ready", track=bound["track"], run_id=bound["run_id"],
                build=bound["build"], settings_sha256=bound["settings_sha256"], evidence=evidence,
                title="Label-roll bore loses the full-height positive radial bound",
                body=("The returned spool retains a positive midplane margin, while its full shaft-height "
                      "radial surface bound is nonpositive. Inspect the inward surface near the recorded "
                      "height and compare it with the source. This screen does not prove solid interference "
                      "or contact. Reproduce with the same input and settings before attributing a cause."),
                authenticity_verified=False, submitted=False)


def web(receipt, blob):
    return finding(reviewer.review_web(receipt, blob, axial=True))


def app(receipt, blob, bundle, cloud, as_of):
    return finding(reviewer.review_app(receipt, blob, bundle, cloud, as_of, axial=True))


def controls():
    cases = {}
    for name in ("identity", "ridge"):
        blob = reviewer.control(name)
        receipt = dict(schema="daedalus.beta_run_receipt.v1", track="web", status="completed",
                       input_sha256=reviewer.SOURCE_SHA, output_sha256=reviewer.sha(blob),
                       run_id="synthetic-" + name, build="synthetic", preset="synthetic",
                       receipt_reference="synthetic", settings_sha256=reviewer.sha(b"synthetic"),
                       quoted_credits=0, posted_debit=0, elapsed_seconds=1)
        cases[name] = web(receipt, blob)
    return dict(schema="daedalus.label_roll_axial_draft_controls.v1", synthetic=True, cases=cases)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--controls", action="store_true")
    p.add_argument("--candidate", type=Path)
    track = p.add_mutually_exclusive_group()
    track.add_argument("--web-receipt", type=Path)
    track.add_argument("--app-receipt", type=Path)
    p.add_argument("--app-bundle", type=Path)
    p.add_argument("--cloud-receipt", type=Path)
    p.add_argument("--plan-as-of")
    args = p.parse_args()
    extra = (args.app_bundle, args.cloud_receipt, args.plan_as_of)
    if args.controls:
        if args.candidate or args.web_receipt or args.app_receipt or any(extra):
            p.error("Controls cannot be combined with external evidence")
        print(json.dumps(controls(), indent=2, allow_nan=False))
        raise SystemExit(0)
    if not args.candidate or not (args.web_receipt or args.app_receipt):
        p.error("A candidate and one track receipt are required")
    if (args.app_receipt and not all(extra)) or (args.web_receipt and any(extra)):
        p.error("APP requires a bundle, cloud receipt and plan timestamp")
    if args.candidate.stat().st_size > reviewer.MAX_BYTES:
        p.error("Candidate exceeds local size limit")
    blob = args.candidate.read_bytes()
    if args.web_receipt:
        result = web(json.loads(args.web_receipt.read_bytes()), blob)
    else:
        result = app(json.loads(args.app_receipt.read_bytes()), blob, json.loads(args.app_bundle.read_bytes()),
                     args.cloud_receipt.read_bytes(), args.plan_as_of)
    print(json.dumps(result, indent=2, allow_nan=False))
