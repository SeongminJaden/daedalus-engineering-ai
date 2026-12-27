"""Draft one camera finding from matching local witness and declared review."""
import argparse
import json
import math
from pathlib import Path

from scripts.screen_workcell_camera_return import review as screen_review


def draft(packet, witness, cap_mm):
    screened = screen_review(packet, cap_mm)
    if witness.get("schema") != "daedalus.workcell_camera_witness.v1" or witness.get("status") != "sampled":
        raise ValueError("Sampled camera witness required")
    matches = [c for c in screened.get("cases", []) if
               c["source_sha256"] == witness["source_sha256"] and
               c["output_sha256"] == witness["candidate_sha256"]]
    if len(matches) != 1:
        raise ValueError("Witness does not bind to one reviewed output")
    case = matches[0]
    w = witness["witness"]
    findings = [r for r in case["camera"]["witnesses"]
                if r["node"] == witness["node"] and r["view"] == witness["view"]]
    if len(findings) != 1:
        raise ValueError("No failed screen at the selected site")
    finding = findings[0]
    if witness["kind"] == "depth":
        depth = w.get("depth_error_mm")
        if ("depth_cap_exceeded" not in finding["reasons"] or
                type(depth) not in (int, float) or not math.isfinite(depth) or
                not math.isclose(depth, finding["max_paired_visible_depth_error_mm"], abs_tol=1e-9)):
            raise ValueError("Depth witness does not match the screen")
        observation = f"Paired depth differs by {depth:.9f} mm along the sampled ray."
    elif witness["kind"] == "visibility":
        before, after = w["source_state"], w["candidate_state"]
        if not ((before == "visible" and after != "visible" and finding["lost"]) or
                (before != "visible" and after == "visible" and finding["gained"])):
            raise ValueError("Visibility witness does not match the screen")
        observation = f"The sampled ray changes from {before} to {after}."
    else:
        raise ValueError("Unknown witness kind")
    track = "WEB" if packet.get("track") == "web" else "APP"
    text = (f"# {track} workcell camera finding — local draft\n\n"
            f"Source SHA-256: {witness['source_sha256']}\n"
            f"Output SHA-256: {witness['candidate_sha256']}\n\n"
            f"At {witness['node']}, {witness['view']} view, ray {w['ray_index']}, "
            f"{observation}\n\n"
            "Reproduce with the pinned source, supplied output and recorded camera origin "
            "and ray direction. Inspect the geometry and capture the relevant view. "
            "Confirm the service receipt and settings manually before submitting. "
            "This draft does not establish service provenance or a rendered-image defect.\n")
    return dict(schema="daedalus.workcell_camera_issue_draft.v1", status="local_draft",
                markdown=text, submission_authorized=False)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("review", type=Path)
    p.add_argument("witness", type=Path)
    p.add_argument("--max-depth-error-mm", required=True, type=float)
    args = p.parse_args()
    print(json.dumps(draft(json.loads(args.review.read_bytes()), json.loads(args.witness.read_bytes()),
                           args.max_depth_error_mm), indent=2, allow_nan=False))
