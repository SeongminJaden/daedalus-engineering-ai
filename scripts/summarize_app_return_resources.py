"""Report file and hypothetical payload savings for quality-screened APP returns."""
import argparse
import json
from pathlib import Path

from scripts.build_app_return_evidence import STRESS_SOURCES
from scripts.plan_app_input_controls import read_pinned
from scripts.select_app_return_tradeoff import select

FIELDS = ("bytes", "hypothetical_payload_bytes", "triangles", "texture_pixels")


def summarize(packets, payload_limit_bytes):
    selection = select(packets, payload_limit_bytes)
    pins = {r["file"]: r for r in read_pinned("app-input-limits-v1.json")["cases"]}
    pin = pins[STRESS_SOURCES[selection["case_id"]]]
    source_profile = None
    rows = []
    for packet in packets:
        resource = packet["resource_profile"]
        a, b = resource.get("source"), resource.get("supplied")
        if not isinstance(a, dict) or not isinstance(b, dict):
            raise ValueError("Missing resource profile")
        if any(type(row.get(k)) is not int or row[k] < 0 for row in (a, b) for k in FIELDS):
            raise ValueError("Expected nonnegative integer resource counts")
        if not a["bytes"] or not a["hypothetical_payload_bytes"]:
            raise ValueError("Source resource denominator is zero")
        if (any(a[k] != pin[k] for k in ("bytes", "triangles"))
                or a["texture_pixels"] != pin["texture_pixels"]):
            raise ValueError("Source resource counts differ from pinned input")
        for profile in (a, b):
            packed, mip = profile.get("packed_accessor_bytes"), profile.get("rgba8_full_mip_bytes")
            if (type(packed) is not int or type(mip) is not int or min(packed, mip) < 0
                    or packed + mip != profile["hypothetical_payload_bytes"]):
                raise ValueError("Inconsistent payload components")
        reference = tuple(a[k] for k in FIELDS)
        if source_profile is not None and reference != source_profile:
            raise ValueError("Source resource profiles differ")
        source_profile = reference
        digest = packet["supplied_sha256"]
        decision = selection["rows"][digest]
        rows.append(dict(sha256=digest, status=decision["status"], failed_screens=decision["failed_screens"],
                         supplied={k:b[k] for k in FIELDS},
                         savings_fraction={k:1-b[k]/a[k] if a[k] else None for k in FIELDS}))
    eligible = [r for r in rows if r["status"] == "eligible"]
    frontier = []
    for row in eligible:
        x = row["supplied"]
        if not any(all(other["supplied"][k] <= x[k] for k in FIELDS[:2])
                   and any(other["supplied"][k] < x[k] for k in FIELDS[:2]) for other in eligible):
            frontier.append(row["sha256"])
    return dict(schema="daedalus.app_return_resource_summary.v1", source_sha256=selection["source_sha256"],
                case_id=selection["case_id"], source=dict(zip(FIELDS, source_profile, strict=True)),
                rows=rows, eligible_frontier_sha256=sorted(frontier),
                selected_sha256=selection["selected_sha256"],
                scope="Local quality-screened file and hypothetical payload comparisons. Negative savings "
                      "mean growth. Payload is not measured VRAM, latency or cloud cost.")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--payload-limit-bytes", required=True, type=int)
    p.add_argument("packets", type=Path, nargs="+")
    args = p.parse_args()
    print(json.dumps(summarize([json.loads(p.read_text()) for p in args.packets], args.payload_limit_bytes),
                     indent=2, allow_nan=False))
