"""Verify the synthetic animated workcell candidate without submitting it."""
import hashlib
import json
from pathlib import Path

from scripts.audit_app_input_limits import inspect_glb
from scripts.audit_web_motion_contract import inspect as channel_contract
from scripts.beta_input_index import archived_scene_matches, web_sources
from scripts.prepare_animated_slide import parse
from scripts.prepare_complex_workcell_motion import build

ROOT = Path(__file__).resolve().parents[1] / "docs/physical_ai"
PINS = {
    "complex-workcell-motion-source-v1.json": "62c786ab951b36e48143c7de9ddd793c90f3cc886186e0330c380affc28d1005",
    "complex-workcell-capture-screen-v1.json": "d26d0036223f329504376589da6485ff3ba996b2da8526162e9cd394eab97c38",
    "web-workcell-static-clearance-v1.json": "ddf867a8bf7cf362f3ea4a84728e989e94b46d42f878a903c188527bc044edd5",
}


def digest(blob):
    return hashlib.sha256(blob).hexdigest()


def pinned(name):
    raw = (ROOT / name).read_bytes()
    if digest(raw) != PINS[name]:
        raise ValueError("Changed source evidence: " + name)
    return json.loads(raw)


def preflight():
    animated, static = build()
    manifest, capture, clearance = (pinned(name) for name in PINS)
    sha = digest(animated)
    if (sha != manifest["animated_sha256"] or digest(static) != manifest["frozen_sha256"]
            or sha != capture["animated_sha256"] or sha != clearance["source_sha256"]
            or clearance["supplied_sha256"] != sha or clearance["status"] != "measured"):
        raise ValueError("Evidence does not bind to the generated candidate")
    a, ab = parse(animated)
    s, sb = parse(static)
    if any(a.get(k) != s.get(k) for k in ("nodes", "meshes", "scenes", "materials")) or ab[:len(sb)] != sb:
        raise ValueError("Animation changed source geometry")
    contract = channel_contract(animated)
    if contract["status"] != "within_contract":
        raise ValueError("Unexpected animation channels")
    history = web_sources()
    exact = sorted(job for job, value in history.items() if value == sha)
    canonical = archived_scene_matches(animated, history)
    limits = inspect_glb(animated)
    limits["image_dimensions"] = [list(d) for d in limits["image_dimensions"]]
    return dict(schema="daedalus.web_workcell_motion_preflight.v1", source_sha256=sha,
                static_sha256=digest(static), bytes=len(animated), input=limits,
                source_geometry_preserved=True, channel_contract=contract,
                archived_exact_jobs=exact, archived_scene_check=canonical,
                indexed_job_count=len(history), source_evidence=PINS,
                source_capture_times_s=capture["usable_sample_times_s"],
                source_sampled_clearances=clearance["rows"],
                live_jobs_verified=False, live_quote=None, live_balance_verified=False,
                submission_authorized=False,
                scope="Synthetic source evidence only. Archived hashes do not establish live novelty. "
                      "Zero surface gap requires contact review; no solid or swept collision claim.")


if __name__ == "__main__":
    print(json.dumps(preflight(), indent=2, allow_nan=False))
