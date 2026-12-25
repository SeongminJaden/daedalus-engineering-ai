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
    return [dict(job=400, source_sha256=workcell["geometry"]["source"]["sha256"]),
            dict(job=402, source_sha256=marker_hash), dict(job=405, source_sha256=roller_hash)]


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
