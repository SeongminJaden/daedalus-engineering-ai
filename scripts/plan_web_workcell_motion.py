"""Prepare a single offline WEB follow-up card for the animated workcell."""
import hashlib
import json

from scripts.prepare_complex_workcell_motion import SOURCE, SHA, build

from pathlib import Path
ROOT = Path(__file__).resolve().parents[1] / "docs/physical_ai"


def digest(blob):
    return hashlib.sha256(blob).hexdigest()


def plan():
    record = json.loads((ROOT / "workcell-web-400.json").read_text())
    if record["job"] != 400:
        raise ValueError("Unexpected historical receipt")
    completed = record["geometry"]["source"]["sha256"]
    manifest = json.loads((ROOT / "complex-workcell-motion-source-v1.json").read_text())
    animated, static = build()
    if (digest(static) != SHA or manifest["source_sha256"] != SHA
            or digest(animated) != manifest["animated_sha256"]):
        raise ValueError("Changed workcell source or animation")
    if digest(animated) == completed:
        raise ValueError("Already completed source")
    return dict(schema="daedalus.web_workcell_followup.v1",
                candidate=dict(file="workcell-motion.glb", sha256=digest(animated), bytes=len(animated)),
                source=dict(file=SOURCE.name, sha256=SHA),
                known_completed=[dict(job=400, source_sha256=completed)],
                proposed_workflow="Modeled Asset / Real-time Render",
                question="Do both staggered pin translations survive optimization?",
                required_live_checks=["authenticated job list and duplicate search", "relevant fix or distinct case",
                                      "quote and balance", "no outstanding overlapping job"],
                live_verified=False, submission_authorized=False,
                scope="Offline proposal only. Historical receipts are incomplete and do not establish novelty.")


if __name__ == "__main__":
    print(json.dumps(plan(), indent=2))
