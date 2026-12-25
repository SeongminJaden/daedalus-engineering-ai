"""Bound screen-to-pin surface clearance between linear translation keyframes."""
import argparse
import json
import math
from pathlib import Path

import numpy as np

from scripts.audit_complex_workcell_motion_return import tracks
from scripts.audit_web_screen_clearance import audit
from scripts.prepare_animated_slide import parse
from scripts.prepare_complex_workcell_motion import TRACKS
from scripts.prepare_web_occlusion_workcell import SCREEN, digest, prepare


def interval_bound(start_gap_mm, end_gap_mm, travel_mm):
    """Lower bound for a linearly translating surface against a fixed surface."""
    if (not all(math.isfinite(v) and v >= 0 for v in (start_gap_mm, end_gap_mm, travel_mm))
            or abs(start_gap_mm-end_gap_mm) > travel_mm + 1e-5):
        raise ValueError("Inconsistent distance or travel")
    # The two endpoint distance cones bound the distance at every intermediate pose.
    return max(0., (start_gap_mm + end_gap_mm - travel_mm)/2 - 1e-6)


def sample_times(motion, subdivisions):
    if type(subdivisions) is not int or subdivisions not in (1, 2, 4):
        raise ValueError("Expected 1, 2 or 4 subdivisions")
    keys = sorted({0., 1., *(float(t) for _,times,_ in motion.values() for t in times if 0 < t < 1)})
    if (len(keys)-1)*subdivisions+1 > 17:
        return None
    return [a+(b-a)*i/subdivisions for a,b in zip(keys,keys[1:])
            for i in range(subdivisions)] + [1.]


def bound(blob, subdivisions=1):
    doc, _ = parse(blob)
    roots = set(doc["scenes"][doc.get("scene", 0)]["nodes"])
    for name in (*TRACKS, SCREEN):
        matches = [i for i,n in enumerate(doc["nodes"]) if n.get("name") == name]
        if len(matches) != 1:
            return dict(status="unresolved", reason="missing_or_ambiguous_node", node=name)
        index = matches[0]
        node = doc["nodes"][index]
        if (index not in roots or any(index in n.get("children", []) for n in doc["nodes"])
                or "skin" in node or "weights" in node or "mesh" not in node):
            return dict(status="unresolved", reason="unsupported_node", node=name)
        mesh = doc["meshes"][node["mesh"]]
        if "weights" in mesh or any("targets" in p for p in mesh["primitives"]):
            return dict(status="unresolved", reason="morph_geometry", node=name)
    motion = tracks(blob)
    if any(v is None for v in motion.values()):
        return dict(status="unresolved", reason="pin_transform")
    times = sample_times(motion, subdivisions)
    if times is None:
        return dict(status="unresolved", reason="keyframe_budget")
    # audit also rejects animation outside the named translations.
    measured = audit(blob, tuple(times))
    if measured["status"] != "measured":
        return dict(status="unresolved", reason=measured.get("reason", "gap_unresolved"))
    gaps = {(r["time_s"], r["node"]):r["surface_gap_mm"] for r in measured["rows"]}
    intervals = []
    for name in TRACKS:
        _, keys, xyz = motion[name]
        def position(t):
            return np.array([np.interp(t, keys, xyz[:,i]) for i in range(3)])
        for a,b in zip(times, times[1:]):
            travel = float(np.linalg.norm(position(b)-position(a))*1000)
            lo, hi = gaps[a,name], gaps[b,name]
            intervals.append(dict(node=name, start_s=a, end_s=b, start_gap_mm=lo,
                                  end_gap_mm=hi, travel_mm=travel,
                                  lower_bound_mm=interval_bound(lo,hi,travel)))
    return dict(schema="daedalus.web_screen_sweep_bound.v1", status="bounded",
                source_sha256=measured["source_sha256"], supplied_sha256=measured["supplied_sha256"],
                intervals=intervals, minimum_lower_bound_mm=min(r["lower_bound_mm"] for r in intervals),
                scope="Conservative surface-distance bound for fixed screen and piecewise linear "
                      "root translations over 0–1 s. Zero is inconclusive. No solid containment, "
                      "deformation, other pairs or physical contact is certified.")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("candidate", type=Path, nargs="?", help="Omit for the pinned synthetic source")
    p.add_argument("--subdivisions", type=int, choices=(1, 2, 4), default=1,
                   help="Subdivide each linear keyframe interval to tighten the bound")
    args = p.parse_args()
    blob = args.candidate.read_bytes() if args.candidate else prepare()[0]
    print(json.dumps(bound(blob, args.subdivisions), indent=2, allow_nan=False))
