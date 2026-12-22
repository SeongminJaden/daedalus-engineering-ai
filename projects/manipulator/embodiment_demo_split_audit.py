"""Audit split inheritance of synthetic demo and policy evaluation rows."""
import argparse
import hashlib
import json
from pathlib import Path

from .embodiment_demo import _unique_fields, load_demo
from .embodiment_pilot import _digest

DEMO = "daedalus.embodiment_demo_evaluation.v1"
POLICY = "daedalus.policy_evaluation.v1"


def check_row(row, sources, groups):
    if not isinstance(row, dict) or row.get("schema") not in (DEMO, POLICY):
        raise ValueError("Unsupported evaluation schema")
    group = row.get("trajectory_group_id")
    if not isinstance(group, str) or group not in groups:
        raise ValueError("Unknown trajectory group")
    if row.get("split") != groups[group]["split"]:
        raise ValueError("Output split differs from source group")
    if row["schema"] == POLICY:
        if row.get("kind") != "synthetic_fixture":
            raise ValueError("Expected synthetic policy fixture")
        file_key, content_key = "demo_file_sha256", "demo_sha256"
    else:
        file_key, content_key = "source_sha256", "content_sha256"
    file_id = row.get(file_key)
    if not isinstance(file_id, str) or file_id not in sources:
        raise ValueError("Unknown source file digest")
    source_group, doc = sources[file_id]
    if group != source_group or row.get(content_key) != doc["content_sha256"]:
        raise ValueError("Source identity does not match trajectory")
    sample = row.get("sample")
    if (type(sample) is not int or not 0 <= sample < len(doc["samples"])
            or row.get("pair_id") != _digest([group, sample])):
        raise ValueError("Invalid source sample or pair identity")


def audit(demos, outputs=()):
    groups, sources = {}, {}
    for path in demos:
        doc, file_id = load_demo(path)
        group = _digest([doc["frame"], doc["units"], doc["samples"]])
        record = groups.setdefault(group, dict(split=doc["split"], sources=[]))
        if record["split"] != doc["split"]:
            raise ValueError(f"Conflicting splits for trajectory {group}: {record['split']} and {doc['split']} in {path}")
        record["sources"].append(dict(path=str(path), file_sha256=file_id, demo_id=doc["demo_id"]))
        sources[file_id] = group, doc
    if not groups:
        raise ValueError("At least one synthetic demonstration is required")
    checked = []
    for path in outputs:
        raw = Path(path).read_bytes()
        count = 0
        for count, line in enumerate(raw.splitlines(), 1):
            try:
                check_row(json.loads(line, object_pairs_hook=_unique_fields), sources, groups)
            except ValueError as exc:
                raise ValueError(f"{path}:{count}: {exc}") from exc
        if not count:
            raise ValueError(f"{path}: empty output")
        checked.append(dict(path=str(path), file_sha256=hashlib.sha256(raw).hexdigest(), rows=count))
    return dict(schema="daedalus.demo_split_audit.v1", independent_groups=len(groups),
                duplicate_sources=sum(len(r["sources"])-1 for r in groups.values()),
                groups=groups, checked_outputs=checked)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("demos", nargs="+", type=Path)
    parser.add_argument("--output", action="append", default=[], type=Path, help="Evaluation JSONL, repeatable")
    args = parser.parse_args()
    try:
        print(json.dumps(audit(args.demos, args.output), sort_keys=True, indent=2))
    except (OSError, ValueError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
