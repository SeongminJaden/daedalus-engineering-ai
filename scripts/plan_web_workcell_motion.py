"""Prepare a single offline WEB follow-up card for the animated workcell."""
import hashlib
import json

from scripts.prepare_complex_workcell_motion import SOURCE, SHA, build

from pathlib import Path
ROOT = Path(__file__).resolve().parents[1] / "docs/physical_ai"


def digest(blob):
    return hashlib.sha256(blob).hexdigest()


def known_completed():
    workcell = json.loads((ROOT / "workcell-web-400.json").read_text())
    marker = json.loads((ROOT / "marker-web-402.json").read_text())
    roller = json.loads((ROOT / "roller-web-405.json").read_text())
    if (workcell["job"], marker["job"], roller["job"]) != (400, 402, 405):
        raise ValueError("Unexpected historical receipts")
    marker_hash = digest((ROOT / "workcell-marker-402-source.glb").read_bytes())
    roller_hash = digest((ROOT / "workcell-roller-405-source.glb").read_bytes())
    if marker_hash != marker["mixed"]["audit"]["sha256"] or roller_hash != roller["source_sha256"]:
        raise ValueError("Historical input differs from receipt")
    rows = [dict(job=400, source_sha256=workcell["geometry"]["source"]["sha256"]),
            dict(job=402, source_sha256=marker_hash), dict(job=405, source_sha256=roller_hash)]
    # Only primary receipt files with an explicit source digest belong here.
    # Derived analyses often use "source" for exported geometry instead.
    primary = {346: "helical-sleeve-web-346.json", 350: "louver-web-350.json",
               356: "gripper-web-356.json", 386: "hollow-block-web-386.json",
               388: "surface-web-388.json", 390: "alpha-web-390.json",
               392: "labels-web-392.json", 398: "fiducial-web-398.json"}
    for job, filename in primary.items():
        receipt = json.loads((ROOT / filename).read_text())
        source_hash = receipt["source"]["sha256"]
        if (receipt["job"] != job or not isinstance(source_hash, str)
                or len(source_hash) != 64 or any(c not in "0123456789abcdef" for c in source_hash)):
            raise ValueError("Invalid primary source receipt")
        rows.append(dict(job=job, source_sha256=source_hash))
    return sorted(rows, key=lambda row: row["job"])


def reject_completed(candidate_sha256, receipts):
    if any(row["source_sha256"] == candidate_sha256 for row in receipts):
        raise ValueError("Already completed source")


def plan():
    completed = known_completed()
    manifest = json.loads((ROOT / "complex-workcell-motion-source-v1.json").read_text())
    animated, static = build()
    if (digest(static) != SHA or manifest["source_sha256"] != SHA
            or digest(animated) != manifest["animated_sha256"]):
        raise ValueError("Changed workcell source or animation")
    reject_completed(digest(animated), completed)
    return dict(schema="daedalus.web_workcell_followup.v1",
                candidate=dict(file="workcell-motion.glb", sha256=digest(animated), bytes=len(animated)),
                source=dict(file=SOURCE.name, sha256=SHA),
                known_completed=completed,
                proposed_workflow="Modeled Asset / Real-time Render",
                question="Do both staggered pin translations survive optimization?",
                required_live_checks=["authenticated job list and duplicate search", "relevant fix or distinct case",
                                      "quote and balance", "no outstanding overlapping job"],
                live_verified=False, submission_authorized=False,
                scope="Offline proposal only. Historical receipts are incomplete and do not establish novelty.")


if __name__ == "__main__":
    print(json.dumps(plan(), indent=2))
