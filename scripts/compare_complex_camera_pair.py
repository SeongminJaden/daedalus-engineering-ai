"""Compare sparse source-projected camera rays on selected workcell bushings."""
import argparse
import hashlib
import json
from pathlib import Path

from scripts.audit_web_bushing_bank_camera import compare as camera_compare
from scripts.audit_web_bushing_camera import GRID, VIEWS
from scripts.check_complex_workcell_bore_resolution import ROOT, PINS

# Fixed corners and interior sites, shared by both source variants.
NODES = ("bushing-0-0", "bushing-0-8", "bushing-1-4",
         "bushing-2-4", "bushing-3-0", "bushing-3-8")


def source_bytes(name):
    if name not in PINS:
        raise ValueError("Unknown source")
    raw = (ROOT / name).read_bytes()
    if hashlib.sha256(raw).hexdigest() != PINS[name]:
        raise ValueError("Changed source")
    return raw


def compare(name, candidate, nodes=NODES):
    if not nodes or len(nodes) > len(NODES) or len(set(nodes)) != len(nodes) or not set(nodes) <= set(NODES):
        raise ValueError("Expected a bounded subset of registered camera targets")
    if len(candidate) > 256 * 1024 * 1024:
        raise ValueError("GLB exceeds local size limit")
    source = source_bytes(name)
    rows = camera_compare(source, candidate, nodes)
    return dict(schema="daedalus.complex_camera_pair.v1", source_sha256=PINS[name],
                candidate_sha256=hashlib.sha256(candidate).hexdigest(), grid=GRID,
                views=list(VIEWS), rows=rows,
                scope="Fixed source-projected rays against opaque static triangles at six "
                      "registered sites. No shading, detector, animation or WEB result is measured.")


def audit():
    a, b = PINS
    return dict(schema="daedalus.complex_camera_pair_control.v1", synthetic_comparison=True,
                result=compare(a, source_bytes(b)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", choices=tuple(PINS), nargs="?")
    parser.add_argument("candidate", type=Path, nargs="?")
    args = parser.parse_args()
    if bool(args.source) != bool(args.candidate):
        parser.error("Provide both source and candidate, or neither for the source-pair control")
    print(json.dumps(compare(args.source, args.candidate.read_bytes()) if args.source else audit(),
                     indent=2, allow_nan=False))
