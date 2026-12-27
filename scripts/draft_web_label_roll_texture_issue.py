"""Prepare one local WEB cue-loss draft from a declared, hash-bound return."""
import argparse
import json
from pathlib import Path

from scripts.review_label_roll_texture_receipt import review
from scripts.review_workcell_label_roll import MAX_BYTES


def draft(receipt, candidate):
    result = review(receipt, candidate, "web", visibility=True)
    visibility = result["visibility"]
    if visibility["status"] != "compared":
        return None
    groups = {}
    for view, rows in visibility["views"].items():
        for row in rows:
            for witness in row["losses"]:
                groups.setdefault(witness["reason"], []).append(dict(view=view, time_s=row["time_s"], **witness))
    if not groups:
        return None
    # File only one mechanism at a time. Other mechanisms require separate verification.
    reason = sorted(groups)[0]
    witnesses = groups[reason]
    w = witnesses[0]
    lines = ["# Label-roll cue loss — local draft", "",
             f"- Declared run: {result['run_id']}", f"- Build: {result['build']}",
             f"- Preset: {result['preset']}", f"- Settings SHA-256: {result['settings_sha256']}",
             f"- Source SHA-256: {visibility['source_sha256']}",
             f"- Return SHA-256: {visibility['candidate_sha256']}", "",
             "## Reproduction",
             "1. Verify the service receipt, source and returned GLB hashes.",
             "2. Record the exact operation and settings from the service.",
             "3. Run the receipt reviewer with --visibility and inspect the indicated probe.", "",
             "## Observed local screen",
             f"Mechanism: {reason}. View: {w['view']}, time: {w['time_s']:g} s, probe: {w['probe_id']}.",
             f"Source RGB: {w['source_rgb']}; return RGB: {w['candidate_rgb']}.",
             f"Candidate visible: {w['candidate_visible']}.", "",
             "This fixed-view geometric screen does not establish rendered recognition or service provenance.",
             "Verify the actual return and attach a matched capture before submitting."]
    return dict(schema="daedalus.web_label_roll_texture_issue_draft.v1", status="local_draft",
                reason=reason, witnesses=witnesses, markdown="\n".join(lines)+"\n",
                evidence_authenticity_verified=False, submission_authorized=False)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("receipt", type=Path)
    p.add_argument("candidate", type=Path)
    a = p.parse_args()
    if a.candidate.stat().st_size > MAX_BYTES:
        p.error("Candidate exceeds local size limit")
    print(json.dumps(draft(json.loads(a.receipt.read_text()), a.candidate.read_bytes()), indent=2, allow_nan=False))
