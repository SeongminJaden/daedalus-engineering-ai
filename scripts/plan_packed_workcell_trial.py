"""Rank local workcell encodings for separate WEB and APP manual review."""
import argparse
import hashlib
import json
from pathlib import Path

from scripts.beta_input_index import archived_scene_matches, web_sources
from scripts.pack_workcell_bushing_positions import build, pack, sha

ROOT = Path(__file__).resolve().parents[1] / "docs/physical_ai"
PINS = {
    "workcell-bushing-packing-v1.json": "a7be948b7ea13b0744cdcc574e1b95c2fa0a2e625cfd16b4e78b37530ac61858",
    "complex-workcell-motion-camera-quality-v1.json": "396b281da23d7cd5e6ab1b248a92a3ea90aeb2cd36169e720a7059579570233e",
}


def pinned(name):
    raw = (ROOT / name).read_bytes()
    if hashlib.sha256(raw).hexdigest() != PINS[name]:
        raise ValueError("Changed local quality evidence")
    return json.loads(raw)


def select(track, capability, options, prior_hashes):
    if track not in ("WEB", "APP"):
        raise ValueError("Unknown track")
    if capability is not None and (capability.get("track") != track or
            type(capability.get("extension_supported")) is not bool or
            not all(isinstance(capability.get(k), str) and capability[k].strip()
                    for k in ("build", "reference"))):
        raise ValueError("Capability needs a track, build and evidence reference")
    rows = []
    for option in sorted(options, key=lambda o: (o["bytes"], o["sha256"])):
        reasons = []
        if not option["local_pass"]:
            reasons.append("local_quality_failed")
        if option["sha256"] in prior_hashes:
            reasons.append("archived_exact_match")
        if option["extension"] and not (capability and capability["extension_supported"]):
            reasons.append("extension_unsupported" if capability else "extension_support_unverified")
        rows.append(dict(option, blockers=reasons))
    selected = next((r["sha256"] for r in rows if not r["blockers"]), None)
    return dict(track=track, preferred_for_manual_review=selected, options=rows,
                live_job_list_verified=False, quote_verified=False, host_approved=False,
                submission_authorized=False,
                required_checks=["live duplicate and job review", "live quote and balance",
                                 *([] if track == "WEB" else ["APP approval, cloud host and billing"]) ])


def audit(capabilities=None):
    capabilities = capabilities or {}
    source, _ = build()
    packed, encoding = pack(source)
    p = pinned("workcell-bushing-packing-v1.json")
    s = pinned("complex-workcell-motion-camera-quality-v1.json")["cases"]["source"]
    if (p["encoding"] != encoding or s["source_sha256"] != sha(source)
            or s["candidate_sha256"] != sha(source) or p["decoded_quality"]["source_sha256"] != sha(source)):
        raise ValueError("Quality evidence does not match input")
    options = [dict(sha256=sha(source), bytes=len(source), extension=None, local_pass=s["decision"] == "pass"),
               dict(sha256=sha(packed), bytes=len(packed), extension=encoding["required_extension"],
                    local_pass=p["decoded_quality"]["decision"] == "pass")]
    history = web_sources()
    web_prior = set(history.values())
    # Canonical matches supplement exact hashes where archived original GLBs exist.
    for blob in (source, packed):
        if archived_scene_matches(blob, history)["matching_jobs"]:
            web_prior.add(sha(blob))
    return dict(schema="daedalus.workcell_encoding_trial_plan.v1", sources=PINS,
                WEB=select("WEB", capabilities.get("WEB"), options, web_prior),
                APP=select("APP", capabilities.get("APP"), options, set()),
                scope="Local ranking only. APP history is not inferred from WEB. "
                      "Declared capability evidence is not authenticated; no run is authorized.")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--capabilities", type=Path, help="Private per-track capability declarations")
    args = p.parse_args()
    print(json.dumps(audit(json.loads(args.capabilities.read_bytes()) if args.capabilities else None),
                     indent=2, allow_nan=False))
