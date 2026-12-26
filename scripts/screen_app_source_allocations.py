"""Bind a declared allocation schedule to a pinned synthetic APP source."""
import argparse
import hashlib
import json
from pathlib import Path

from scripts.plan_app_residency_controls import REPORT, REPORT_SHA
from scripts.screen_app_allocation_lifetimes import screen
from scripts.summarize_app_gpu_samples import number


def source_row(digest):
    raw = REPORT.read_bytes()
    if hashlib.sha256(raw).hexdigest() != REPORT_SHA:
        raise ValueError("Pinned residency report changed")
    rows = [r for r in json.loads(raw)["rows"] if r["sha256"] == digest]
    if len(rows) != 1:
        raise ValueError("Unknown or ambiguous source digest")
    return rows[0]


def review(record):
    if record.get("schema") != "daedalus.app_source_allocations.v1":
        raise ValueError("Unsupported allocation record")
    row = source_row(record["source_sha256"])
    copies = record["copies"]
    if type(copies) is not int or copies not in (1, 2):
        raise ValueError("Specify one or two modeled copies")
    allocations = record["allocations"]
    required = {(i, kind): row[field] for i in range(copies)
                for kind, field in (("geometry", "packed_geometry_bytes"), ("texture", "mip_rgba8_bytes"))}
    seen = set()
    for item in allocations:
        kind = item.get("kind")
        if kind in ("scratch", "other"):
            continue
        if kind not in ("geometry", "texture") or type(item.get("copy")) is not int:
            raise ValueError("Unknown allocation category or copy")
        key = item["copy"], kind
        if key not in required or key in seen:
            raise ValueError("Duplicate or unregistered source allocation")
        seen.add(key)
        if number(item["size_mib"]) * 1024**2 < required[key]:
            raise ValueError("Allocation smaller than pinned source model")
    if seen != set(required):
        raise ValueError("Missing source allocation")
    result = screen(allocations, record["budget_mib"])
    result.pop("schema")
    result.pop("scope")
    return dict(schema="daedalus.app_source_allocation_review.v1", source_sha256=row["sha256"],
                source_file=row["name"], report_sha256=REPORT_SHA, copies=copies, **result,
                scope="Declared allocation sizes cover the pinned packed geometry and RGBA8 mip "
                      "model. Lifetimes and other allocations are assumptions. Actual GPU "
                      "residency, APP execution and spending are unverified.")


def audit():
    raw = REPORT.read_bytes()
    if hashlib.sha256(raw).hexdigest() != REPORT_SHA:
        raise ValueError("Pinned residency report changed")
    row = max(json.loads(raw)["rows"], key=lambda r: r["single_scene_bytes"])
    rows = []
    for delay in (0., 1.):
        allocations = []
        for copy in range(2):
            start = copy * delay
            for kind, field in (("geometry","packed_geometry_bytes"), ("texture","mip_rgba8_bytes")):
                allocations.append(dict(allocation_id=f"{copy}-{kind}", kind=kind, copy=copy,
                                        size_mib=row[field]/1024**2, start_range_s=[start,start],
                                        end_range_s=[start+1,start+1]))
        result = review(dict(schema="daedalus.app_source_allocations.v1", source_sha256=row["sha256"],
                             copies=2, allocations=allocations, budget_mib=150))
        rows.append(dict(copy_delay_s=delay, **result))
    return dict(schema="daedalus.app_source_allocation_control.v1", synthetic=True, rows=rows)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("record", type=Path, nargs="?", help="Private declared schedule; omit for control")
    args = p.parse_args()
    print(json.dumps(review(json.loads(args.record.read_text())) if args.record else audit(), indent=2, allow_nan=False))
