"""Prepare a local contrast-loss draft from a declared WEB return."""
import argparse
import json
from pathlib import Path

from scripts.review_label_roll_texture_receipt import review
from scripts.review_workcell_label_roll import MAX_BYTES


def draft(receipt, candidate):
    result = review(receipt, candidate, "web", mips=True)
    screen = result["mips"]
    if screen["status"] != "compared" or result["motion"]["status"] != "compared":
        return None
    witnesses = [dict(view=view, time_s=row["time_s"], probe_id=i,
                      **screen["attenuated_probes"][str(i)])
                 for view, rows in screen["views"].items() for row in rows
                 for i in row["attenuated_probe_ids"]]
    if not witnesses:
        return None
    w = witnesses[0]
    markdown = "\n".join([
        "# Label-roll texture contrast attenuation — local draft", "",
        f"- Declared run: {result['run_id']}",
        f"- Build: {result['build']}",
        f"- Preset: {result['preset']}",
        f"- Settings SHA-256: {result['settings_sha256']}",
        f"- Source SHA-256: {screen['source_sha256']}",
        f"- Return SHA-256: {screen['candidate_sha256']}", "",
        "## Reproduction",
        "1. Verify the service receipt and the source and return hashes.",
        "2. Reproduce the recorded operation and settings.",
        "3. Run the receipt reviewer with --mips and inspect the witness below.", "",
        "## Local observation",
        f"Source-visible view {w['view']}, {w['time_s']:g} s, probe {w['probe_id']}.",
        f"Source RGB {w['source_rgb']}; candidate RGB {w['candidate_rgb']}.",
        f"Encoded-RGB contrast {w['source_contrast']:.2f} to {w['candidate_contrast']:.2f}.",
        "The candidate's actual occlusion and rendered detection require separate review.",
        "Verify the service provenance and attach a matched capture before submitting.", "",
    ])
    return dict(schema="daedalus.web_label_roll_mip_issue_draft.v1", status="local_draft",
                witnesses=witnesses, markdown=markdown, evidence_authenticity_verified=False,
                submission_authorized=False)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("receipt", type=Path)
    p.add_argument("candidate", type=Path)
    args = p.parse_args()
    if args.candidate.stat().st_size > MAX_BYTES:
        p.error("Candidate exceeds local size limit")
    print(json.dumps(draft(json.loads(args.receipt.read_text()), args.candidate.read_bytes()), indent=2))
