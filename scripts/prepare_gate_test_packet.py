"""Prepare one local synthetic gate GLB and a non-authorizing review manifest."""
import argparse
import json
from pathlib import Path

from scripts import beta_input_index as index
from scripts import preflight_gate_scene as scene
from scripts import review_workcell_gate_return as gate


def manifest(blob):
    if gate.sha(blob) != gate.SOURCE_SHA256:
        raise ValueError("Only the pinned synchronized synthetic scene is supported")
    sources = index.web_sources()
    raw_matches = sorted(job for job, digest in sources.items() if digest == gate.sha(blob))
    canonical = index.archived_scene_matches(blob, sources)
    screen = scene.measure(blob, scene.inspect(blob))
    return dict(schema="daedalus.gate_test_packet.v1", synthetic=True,
                file="synchronized-gate.glb", sha256=gate.sha(blob), bytes=len(blob),
                canonical_sha256=index.canonical_glb_digest(blob),
                archived_exact_jobs=raw_matches, archived_canonical=canonical,
                local_preflight_passed=screen["local_preflight_passed"],
                offline_candidate=(screen["local_preflight_passed"] and not raw_matches
                                   and not canonical["matching_jobs"]),
                live_job_list_verified=False, live_quote_verified=False, live_balance_verified=False,
                web_submission_authorized=False, app_submission_authorized=False,
                scope="Local archive comparison only. Check the live job list, guide, quote and budget "
                      "before any WEB action. APP separately requires approval and an authorized closed-cloud plan.")


def write_packet(directory):
    directory = Path(directory)
    if directory.exists():
        raise FileExistsError(directory)
    blob = gate.source_blob()
    report = manifest(blob)
    if not report["offline_candidate"]:
        raise ValueError("Candidate failed local screen or matches an archived input")
    directory.mkdir(parents=False, exist_ok=False)
    with (directory / report["file"]).open("xb") as out:
        out.write(blob)
    with (directory / "manifest.json").open("x", encoding="utf-8") as out:
        json.dump(report, out, indent=2, allow_nan=False)
        out.write("\n")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, help="New local directory; parent must already exist")
    args = parser.parse_args()
    report = write_packet(args.output_dir) if args.output_dir else manifest(gate.source_blob())
    print(json.dumps(report, indent=2, allow_nan=False))
