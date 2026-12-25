"""Export and validate paired design inputs and outcomes from the fixed-design coverage audit."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

from . import embodiment_radial_cross_task_coverage as coverage

SCHEMA = "daedalus.embodiment.radial_cross_task_pairs.v1"
COVERAGE_SHA = "b5f640f6996b344367af9bc85a092126b2a99f1109ee8e7d958ac48b9a11a6ac"


def encode(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n").encode()


def sha(value):
    return hashlib.sha256(encode(value)).hexdigest()


def export():
    source = coverage.audit()
    if sha(source) != COVERAGE_SHA:
        raise ValueError("Unverified cross-task audit")
    inputs, outcomes = [], []
    for index, record in enumerate(source["rows"]):
        task = record["task"]
        identity = dict(design_sha256=source["design_sha256"], model_sha256=source["model_sha256"],
                        task_id=record["task_id"], protocol=record["protocol"], split=task["split"])
        if task["split"] != "held_out" or task["family"] in source["training_families"]:
            raise ValueError("Evaluation split overlaps training")
        pair_id = sha(dict(schema=SCHEMA, **identity))
        inputs.append(dict(pair_id=pair_id, **identity, task=task,
                           family_split_group=task["family"], source_row=index))
        result = {k:v for k,v in record.items() if k not in ("task","task_id","protocol","evidence")}
        evidence = record["evidence"]
        source_hashes = (source["route_sources"] if evidence=="verified_3.5mm_route" else
                         {evidence:source["sources"][evidence]})
        outcomes.append(dict(pair_id=pair_id, source_row=index, evidence=evidence,
                             evidence_sha256=source_hashes, result=result))
    return dict(schema=SCHEMA, usage="synthetic_evaluation_only", coverage_sha256=COVERAGE_SHA,
                training=dict(content_sha256=source["train_content_sha256"], families=source["training_families"]),
                excluded_design_sha256=source["excluded_completed_wall_design_sha256"],
                source_archives=source["sources"], route_archives=source["route_sources"],
                inputs=inputs, outcomes=outcomes)


def unique_keys(pairs):
    obj = {}
    for k,v in pairs:
        if k in obj:
            raise ValueError("Duplicate JSON field")
        obj[k] = v
    return obj


def read_verified(raw):
    document = json.loads(raw, object_pairs_hook=unique_keys)
    if not isinstance(document,dict) or document.get("schema")!=SCHEMA:
        raise ValueError("Unrecognized paired export version")
    expected = export()
    for table in ("inputs","outcomes"):
        rows = document.get(table)
        if not isinstance(rows,list) or any(not isinstance(r,dict) or not isinstance(r.get("pair_id"),str) for r in rows):
            raise ValueError("Invalid paired row")
        ids = [r["pair_id"] for r in rows]
        if len(set(ids)) != len(ids) or set(ids)!={r["pair_id"] for r in expected[table]}:
            raise ValueError("Incomplete, duplicate or unknown pair identities")
    if encode(document)!=encode(expected):
        raise ValueError("Export differs from authoritative evidence")
    return document


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--validate",type=Path,help="Read and validate an existing exported JSON document")
    args = parser.parse_args()
    document = read_verified(args.validate.read_bytes()) if args.validate else export()
    sys.stdout.buffer.write(encode(document))


if __name__ == "__main__":
    main()
