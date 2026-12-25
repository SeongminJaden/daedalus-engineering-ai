"""Prepare one locally verified screened-workcell GLB without submitting it."""
import argparse
import json
from pathlib import Path

from scripts.prepare_web_occlusion_workcell import digest, prepare, proposal

FILE = "screen.glb"
MANIFEST = "manifest.json"


def manifest(blob, plan):
    sha = digest(blob)
    if (sha != plan["source_sha256"] or plan["source_matches"]
            or plan["archived_scene_check"]["matching_jobs"]):
        raise ValueError("Source is changed or matches an archived job")
    return dict(schema="daedalus.web_single_case.v1",case_id="screened-workcell",
                file=FILE,sha256=sha,bytes=len(blob),historical_jobs_checked=plan["historical_jobs_checked"],
                archived_scene_check=plan["archived_scene_check"],
                question=plan["question"],live_job_list_verified=False,submission_authorized=False,
                quote_credits=None,required_checks=plan["required_checks"])


def verify(directory):
    directory = Path(directory)
    blob = (directory / FILE).read_bytes()
    recorded = json.loads((directory / MANIFEST).read_text())
    expected = manifest(blob,proposal())
    if recorded != expected:
        raise ValueError("Manifest does not match the pinned source and historical index")
    return expected


def write(directory):
    directory = Path(directory)
    blob, _ = prepare()
    record = manifest(blob,proposal())
    directory.mkdir(parents=False,exist_ok=False)
    with (directory / FILE).open("xb") as out:
        out.write(blob)
    with (directory / MANIFEST).open("x") as out:
        json.dump(record,out,indent=2,allow_nan=False)
        out.write("\n")
    return verify(directory)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    mode = p.add_mutually_exclusive_group(required=True)
    mode.add_argument("--output-dir",type=Path,help="Create a new directory with one GLB")
    mode.add_argument("--verify-dir",type=Path,help="Check an existing local packet")
    args = p.parse_args()
    print(json.dumps(write(args.output_dir) if args.output_dir else verify(args.verify_dir),indent=2))
