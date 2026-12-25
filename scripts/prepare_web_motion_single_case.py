"""Prepare one source-bound animated WEB candidate without uploading it."""
import argparse
import json
from pathlib import Path

from scripts.beta_input_index import archived_scene_matches, web_sources
from scripts.plan_web_workcell_motion import plan
from scripts.prepare_complex_workcell_motion import build, sample
from scripts.prepare_web_occlusion_workcell import digest

FILE = "workcell-motion.glb"
MANIFEST = "manifest.json"


def record():
    blob, static = build()
    card = plan()
    sha = digest(blob)
    if (sha != card["candidate"]["sha256"] or len(blob) != card["candidate"]["bytes"]
            or digest(static) != card["source"]["sha256"]):
        raise ValueError("Changed workcell candidate")
    sources = web_sources()
    exact = sorted(job for job, value in sources.items() if value == sha)
    scene = archived_scene_matches(blob, sources)
    if exact or scene["matching_jobs"]:
        raise ValueError("Previously submitted input")
    samples = {str(t): sample(blob, t) for t in (0, .25, .5, .75, 1)}
    return blob, dict(schema="daedalus.web_motion_single_case.v1", file=FILE,
                      sha256=sha, bytes=len(blob), base_sha256=digest(static),
                      historical_jobs_checked=len(sources), archived_scene_check=scene,
                      source_track_samples=samples, question=card["question"],
                      live_job_list_verified=False, submission_authorized=False,
                      quote_credits=None, required_checks=card["required_live_checks"])


def verify(directory):
    directory = Path(directory)
    blob, expected = record()
    if ((directory / FILE).read_bytes() != blob
            or json.loads((directory / MANIFEST).read_text()) != expected):
        raise ValueError("Motion packet differs from pinned candidate")
    return expected


def write(directory):
    blob, data = record()
    directory = Path(directory)
    directory.mkdir(parents=False, exist_ok=False)
    with (directory / FILE).open("xb") as out:
        out.write(blob)
    with (directory / MANIFEST).open("x") as out:
        json.dump(data, out, indent=2, allow_nan=False)
        out.write("\n")
    return verify(directory)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--output-dir", type=Path)
    mode.add_argument("--verify-dir", type=Path)
    args = parser.parse_args()
    print(json.dumps(write(args.output_dir) if args.output_dir else verify(args.verify_dir), indent=2))
