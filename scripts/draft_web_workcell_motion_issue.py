"""Draft one manually verified motion finding from a bound WEB quality review."""
import argparse
import json
from pathlib import Path

from scripts.review_web_workcell_quality_receipt import MAX_BYTES, control, review


def draft(packet):
    if packet.get("schema") != "daedalus.web_workcell_quality_receipt.v1" or packet.get("track") != "WEB":
        raise ValueError("Expected bound WEB quality review")
    q = packet["quality"]
    if (packet["source_sha256"] != q["source_sha256"] or
            packet["output_sha256"] != q["candidate_sha256"]):
        raise ValueError("Quality identity mismatch")
    motion = q["motion_geometry"]
    if motion["motion_pass"]:
        return None
    limit = motion["limits"]["track_error_mm"]
    groups = {}
    for name, row in motion["tracks"].items():
        status, error, time = row["status"], row["max_error_mm"], row["worst_time_s"]
        if status != "channel_present" or error is None or error > limit:
            groups.setdefault(status, []).append((name, error, time))
    if not groups:
        raise ValueError("Motion failure lacks a track witness")
    # One report per observed status. Camera losses can be downstream symptoms.
    status = sorted(groups)[0]
    rows = sorted(groups[status])
    lines = ["# WEB workcell motion finding — local draft", "",
             f"- Declared run: {packet['run_id']}",
             f"- Declared build: {packet['build']}",
             f"- Settings SHA-256: {packet['settings_sha256']}",
             f"- Source SHA-256: {packet['source_sha256']}",
             f"- Output SHA-256: {packet['output_sha256']}", "",
             "## Reproduction",
             "1. Verify the source and output hashes and the actual service receipt.",
             "2. Record the service preset, build and steps used to process the animated workcell.",
             "3. Run the local receipt reviewer on the returned GLB and inspect both translation tracks.",
             "", "## Expected and observed",
             f"Expected: named translation tracks remain within the local {limit:g} mm screen.",
             f"Observed track status: {status}."]
    for name, error, time in rows:
        value = f"{error:.3f} mm" if error is not None else "unresolved"
        lines.append(f"- {name}: maximum error {value} at {time} s.")
    lines += ["", "## Evidence",
              "- Attach a redacted playback capture and the bound local report after checking the service receipt.",
              "- Camera changes may follow motion loss. Verify their cause before filing another issue.",
              "- This draft does not establish service provenance or authorize submission."]
    return dict(schema="daedalus.web_workcell_motion_issue_draft.v1", status="local_draft",
                run_id=packet["run_id"], source_sha256=packet["source_sha256"],
                output_sha256=packet["output_sha256"], observed_status=status,
                affected_tracks=[r[0] for r in rows], markdown="\n".join(lines)+"\n",
                service_provenance_verified=False, submission_authorized=False)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("receipt", type=Path, nargs="?")
    p.add_argument("candidate", type=Path, nargs="?")
    args = p.parse_args()
    if bool(args.receipt) != bool(args.candidate):
        p.error("Provide both receipt and candidate")
    if args.candidate and args.candidate.stat().st_size > MAX_BYTES:
        p.error("Candidate exceeds local size limit")
    packet = review(json.loads(args.receipt.read_bytes()), args.candidate.read_bytes()) if args.receipt else control()["review"]
    print(json.dumps(draft(packet), indent=2, allow_nan=False))
