"""Audit frozen task families or run the matched wall study on development data only."""
import argparse
import json
from pathlib import Path
import re

from .embodiment_demo import load_demo, _unique_fields
from .embodiment_pilot import _digest
from .embodiment_walls import wall_rows


ROOT = Path(__file__).resolve().parents[2]/"docs/physical_ai"
MANIFEST = ROOT/"embodiment-tasks-v1"/"manifest.json"
FAMILIES = {"lateral_transfer":"development","vertical_approach":"held_out"}


def _group(doc):
    return _digest([doc["frame"],doc["units"],doc["samples"]])


def audit(manifest=MANIFEST):
    path = Path(manifest)
    spec = json.loads(path.read_bytes(),object_pairs_hook=_unique_fields)
    if spec.get("schema")!="daedalus.task_families.v1" or not isinstance(spec.get("tasks"),list):
        raise ValueError("Unknown task manifest")
    groups = {_group(load_demo(ROOT/name)[0]) for name in ("embodiment-demo-v1.json","embodiment-return-v1.json")}
    seen = set()
    lineage_splits = {}
    rows = []
    for item in spec["tasks"]:
        if set(item)!={"demo_id","family","lineage","split","content_sha256"}:
            raise ValueError("Invalid task entry")
        name = item["demo_id"]
        if not isinstance(name,str) or not re.fullmatch("[a-z0-9_-]+",name) or name in seen:
            raise ValueError("Duplicate or invalid task identifier")
        family,split,lineage = item["family"],item["split"],item["lineage"]
        if family not in FAMILIES or FAMILIES[family]!=split or not isinstance(lineage,str) or not lineage:
            raise ValueError("Invalid family or split")
        if lineage_splits.setdefault(lineage,split)!=split:
            raise ValueError("Template lineage crosses splits")
        doc,_ = load_demo(path.with_name(name+".json"),split)
        if doc["demo_id"]!=name or doc["content_sha256"]!=item["content_sha256"]:
            raise ValueError("Manifest identity or pinned content mismatch")
        group = _group(doc)
        if group in groups:
            raise ValueError("Duplicate or exploratory trajectory group")
        groups.add(group)
        seen.add(name)
        rows.append(dict(item,trajectory_group_id=group))
    if {r["family"] for r in rows}!=set(FAMILIES):
        raise ValueError("Missing development or reserved family")
    return dict(schema=spec["schema"],manifest_sha256=_digest(spec),tasks=rows)


def development_rows(manifest=MANIFEST,policy=ROOT/"embodiment-policy-v1.json"):
    ledger = audit(manifest)
    for task in ledger["tasks"]:
        if task["split"]!="development":
            continue
        source = Path(manifest).with_name(task["demo_id"]+".json")
        for result in wall_rows(policy,source):
            motion = result["motion"]
            if motion["split"]!="development" or motion["demo_sha256"]!=task["content_sha256"]:
                raise ValueError("Evaluation identity differs from audited development input")
            yield dict(task=task,manifest_sha256=ledger["manifest_sha256"],evaluation=result)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode",choices=("audit","development"))
    args = parser.parse_args()
    rows = [audit()] if args.mode=="audit" else development_rows()
    for row in rows:
        print(json.dumps(row,sort_keys=True,allow_nan=False))


if __name__=="__main__":
    main()
