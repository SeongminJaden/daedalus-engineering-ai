"""Build a local, source-bound occlusion evidence packet for one supplied GLB."""
import argparse
import json
from pathlib import Path

from scripts.audit_web_occlusion_return import compare


def observations(rows):
    """Describe differing rays without asserting a product defect or its cause."""
    out = []
    for row in rows:
        transitions = row["transitions"]
        lost = transitions.get("visible_to_occluded", 0) + transitions.get("visible_to_target_miss", 0)
        exposed = transitions.get("occluded_to_visible", 0)
        if lost:
            out.append(dict(view=row["view"], mechanism="source_visibility_lost", rays=lost))
        if exposed:
            out.append(dict(view=row["view"], mechanism="source_occlusion_lost", rays=exposed))
    return out


def packet(blob):
    result = compare(blob)
    return dict(schema="daedalus.web_occlusion_evidence.v1",
                input_sha256=result["source_sha256"], supplied_sha256=result["supplied_sha256"],
                measurement=result, observations=observations(result["rows"]),
                service_provenance=None, elapsed_seconds=None, credit_debit=None,
                scope="Local ray evidence only. Review geometry, camera, animation and service "
                      "receipt before making a product issue claim.")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("candidate", type=Path)
    args = p.parse_args()
    print(json.dumps(packet(args.candidate.read_bytes()), indent=2, allow_nan=False))
