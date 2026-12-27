"""Prepare one local WEB separation finding from a declared completed receipt."""
import argparse
import json
from pathlib import Path

from scripts.prepare_label_roll_texture_motion import SOURCE_SHA
from scripts.review_label_roll_jaw_clearance import compare
from scripts.review_workcell_label_roll import MAX_BYTES, bind_receipt


def draft(receipt, candidate):
    bind_receipt(receipt, candidate, "web", expected_input=SOURCE_SHA)
    screen = compare(candidate)
    if screen["status"] != "compared" or not screen["lost_separation"]:
        return None
    # One mechanism per draft, with a witness for each affected jaw.
    witnesses = [dict(jaw=n, source=screen["source"][n], candidate=screen["candidate"][n])
                 for n in screen["lost_separation"]]
    lines = ["# Label-roll jaw separation — local draft", "",
             f"- Declared run: {receipt['run_id']}", f"- Build: {receipt['build']}",
             f"- Preset: {receipt['preset']}", f"- Settings SHA-256: {receipt['settings_sha256']}",
             f"- Source SHA-256: {screen['source_sha256']}",
             f"- Return SHA-256: {screen['candidate_sha256']}", "",
             "## Reproduction",
             "1. Verify the completed service receipt and both GLB hashes.",
             "2. Record the operation and exact settings.",
             "3. Run the receipt reviewer with --jaw-clearance and inspect the times below.", "",
             "## Local separation screen"]
    for w in witnesses:
        a, b = w["source"], w["candidate"]
        lines.append(f"- {w['jaw']}: source {a['min_x_gap_mm']:.3f} mm at {a['time_s']:g} s; "
                     f"return {b['min_x_gap_mm']:.3f} mm at {b['time_s']:g} s.")
    lines.extend(["", "The X-axis bounds no longer establish separation. This does not prove contact.",
                  "Verify service provenance, coordinate frames and a matched capture before submission."])
    return dict(schema="daedalus.web_label_roll_jaw_issue_draft.v1", status="local_draft",
                witnesses=witnesses, markdown="\n".join(lines)+"\n",
                evidence_authenticity_verified=False, submission_authorized=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("receipt", type=Path)
    parser.add_argument("candidate", type=Path)
    args = parser.parse_args()
    if args.candidate.stat().st_size > MAX_BYTES:
        parser.error("Candidate exceeds local size limit")
    print(json.dumps(draft(json.loads(args.receipt.read_bytes()), args.candidate.read_bytes()),
                     indent=2, allow_nan=False))
