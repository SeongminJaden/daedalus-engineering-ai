"""Prepare a distinct synthetic workcell with a deliberately open inspection screen."""
import argparse
import json
from pathlib import Path

from scripts.beta_input_index import archived_scene_matches, canonical_glb_digest, web_sources
from scripts.compare_web_screen_visibility import open_screen
from scripts.prepare_web_occlusion_workcell import digest, prepare


def build():
    source, _ = prepare()
    return open_screen(source)


def proposal():
    blob = build()
    history = web_sources()
    fingerprint = canonical_glb_digest(blob)
    return dict(schema="daedalus.web_open_screen_proposal.v1", source_sha256=digest(blob),
                canonical_sha256=fingerprint, bytes=len(blob), archived_jobs_checked=len(history),
                exact_matches=sorted(job for job, sha in history.items() if sha == digest(blob)),
                archived_scene_check=archived_scene_matches(blob, history),
                question="Does optimization preserve the open inspection screen and its elevated camera visibility?",
                live_job_list_verified=False, submission_authorized=False,
                required_checks=["live job list and issue replies", "quote and balance", "manual confirmation"],
                scope="Authored open-sided screen in a synthetic moving-pin workcell. "
                      "Archive matching cannot establish live novelty or service behavior.")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output", type=Path, help="Write the synthetic GLB to this new file")
    args = p.parse_args()
    if args.output:
        with args.output.open("xb") as f:
            f.write(build())
    print(json.dumps(proposal(), indent=2))
