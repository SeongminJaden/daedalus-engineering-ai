"""Compare one local return against the authored open-screen workcell."""
import argparse
import json
from pathlib import Path

from scripts.audit_web_occlusion_return import compare as visibility
from scripts.compare_web_screen_surface import compare as surface
from scripts.prepare_web_open_screen_case import build, digest


def compare(candidate):
    source = build()
    geometry = surface(candidate, source=source)
    rays = visibility(candidate, source=source)
    for result in (geometry, rays):
        if (result["source_sha256"], result["supplied_sha256"]) != (digest(source), digest(candidate)):
            raise ValueError("Evidence asset mismatch")
    return dict(schema="daedalus.web_open_screen_return.v1", source_sha256=digest(source),
                supplied_sha256=digest(candidate), surface=geometry, visibility=rays,
                service_provenance=None, credit_debit=None,
                scope="Static screen and fixed-time source-projected rays. "
                      "No service result, continuous visibility or physical contact is inferred.")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("candidate", type=Path)
    args = p.parse_args()
    print(json.dumps(compare(args.candidate.read_bytes()), indent=2, allow_nan=False))
