"""Compare bounded moving-pin surface separation against the pinned workcell."""
import argparse
from functools import lru_cache
import hashlib
import json
from pathlib import Path

from scripts.bound_web_pin_pair_sweep import bound
from scripts.prepare_animated_slide import parse
from scripts.prepare_complex_workcell_motion import TRACKS, build


def digest(blob):
    return hashlib.sha256(blob).hexdigest()


def rigid_pins(blob):
    doc, _ = parse(blob)
    for name in TRACKS:
        matches = [i for i, node in enumerate(doc["nodes"]) if node.get("name") == name]
        if len(matches) != 1:
            raise ValueError("Missing or ambiguous pin")
        node = doc["nodes"][matches[0]]
        if "mesh" not in node or "skin" in node or "weights" in node:
            raise ValueError("Unsupported pin geometry")
        mesh = doc["meshes"][node["mesh"]]
        if "weights" in mesh or any("targets" in p for p in mesh["primitives"]):
            raise ValueError("Morphing pin geometry")


@lru_cache(maxsize=3)
def baseline(subdivisions):
    source, _ = build()
    rigid_pins(source)
    return bound(source, subdivisions)


def compare(blob, subdivisions=1):
    if type(subdivisions) is not int or subdivisions not in (1, 2, 4):
        raise ValueError("Expected 1, 2 or 4 subdivisions")
    source, _ = build()
    ref = baseline(subdivisions)
    result = dict(schema="daedalus.web_pin_pair_sweep_comparison.v1",
                  source_sha256=digest(source), supplied_sha256=digest(blob),
                  subdivisions=subdivisions, source=ref, supplied=None,
                  scope="Conservative surface-distance bounds for two rigid translating pins. "
                        "A zero bound is inconclusive. No solid containment, other pairs or service result.")
    try:
        rigid_pins(blob)
        supplied = bound(blob, subdivisions)
    except (ValueError, KeyError, IndexError, TypeError) as exc:
        supplied = dict(status="unresolved", reason=str(exc))
    result["supplied"] = supplied
    result["status"] = ("bounded" if ref["status"] == supplied["status"] == "bounded" else "unresolved")
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("candidate", type=Path)
    p.add_argument("--subdivisions", type=int, choices=(1, 2, 4), default=1)
    args = p.parse_args()
    print(json.dumps(compare(args.candidate.read_bytes(), args.subdivisions), indent=2, allow_nan=False))
