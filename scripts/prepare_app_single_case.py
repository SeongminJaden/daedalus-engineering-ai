"""Prepare one eligible local APP control without provisioning or uploading."""
import argparse
import json
from pathlib import Path
import zipfile

from scripts.audit_app_stress_texture import reference
from scripts.bind_app_control_completion import planned_completion
from scripts.plan_app_input_controls import ROOT, plan
from scripts.preflight_app_case import preflight

FILE = "input.glb"
MANIFEST = "manifest.json"


def source_bytes(name):
    if name.startswith("surface-"):
        return reference(name)
    with zipfile.ZipFile(ROOT / "app-workcell-001.zip") as archive:
        return archive.read(name)


def record(case, limit, attested=()):
    proposal = plan(limit, attested_sha256=attested)
    matches = [r for r in proposal["rows"] if r["case_id"] == case]
    if len(matches) != 1 or matches[0]["status"] != "candidate":
        raise ValueError("Case is not an eligible offline candidate")
    blob = source_bytes(matches[0]["file"])
    check = preflight(case,blob,limit,attested_sha256=attested)
    if check["proposal_status"] != "candidate":
        raise ValueError("Candidate prerequisites changed")
    return blob, dict(schema="daedalus.app_single_case.v1",case_id=case,file=FILE,
                      source_file=matches[0]["file"],sha256=check["sha256"],bytes=len(blob),
                      payload_limit_bytes=limit,payload=check["payload"],input_limits=check["input_limits"],
                      submission_authorized=False,host_verified=False,quote_credits=None,
                      required_external_checks=check["required_external_checks"])


def verify(directory, attested=()):
    directory = Path(directory)
    data = json.loads((directory / MANIFEST).read_text())
    blob, expected = record(data["case_id"],data["payload_limit_bytes"],attested)
    if data != expected or (directory / FILE).read_bytes() != blob:
        raise ValueError("APP packet does not match pinned source and plan")
    return expected


def write(directory, case, limit, attested=()):
    blob, data = record(case,limit,attested)
    directory = Path(directory)
    directory.mkdir(parents=False,exist_ok=False)
    with (directory / FILE).open("xb") as out:
        out.write(blob)
    with (directory / MANIFEST).open("x") as out:
        json.dump(data,out,indent=2,allow_nan=False)
        out.write("\n")
    return verify(directory,attested)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    mode = p.add_mutually_exclusive_group(required=True)
    mode.add_argument("--output-dir",type=Path)
    mode.add_argument("--verify-dir",type=Path)
    p.add_argument("--case")
    p.add_argument("--payload-limit-bytes",type=int)
    p.add_argument("--verified-completion",type=Path,action="append",default=[])
    args = p.parse_args()
    attested = [planned_completion(json.loads(path.read_text())) for path in args.verified_completion]
    if args.output_dir and (not args.case or args.payload_limit_bytes is None):
        p.error("Writing requires --case and --payload-limit-bytes")
    result = (write(args.output_dir,args.case,args.payload_limit_bytes,attested)
              if args.output_dir else verify(args.verify_dir,attested))
    print(json.dumps(result,indent=2))
