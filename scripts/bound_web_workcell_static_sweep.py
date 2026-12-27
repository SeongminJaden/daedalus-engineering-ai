"""Bound rigid moving-pin surface distance to the complete static workcell."""
import argparse
from functools import lru_cache
import hashlib
import json
from pathlib import Path

import numpy as np

from scripts.audit_web_visibility_return import at_time, geometry
from scripts.audit_web_workcell_static_clearance import SurfaceTree
from scripts.bound_web_screen_sweep import interval_bound, sample_times
from scripts.prepare_animated_slide import parse
from scripts.prepare_complex_workcell_motion import TRACKS, build


def rigid_scene(blob):
    doc, _ = parse(blob)
    for node in doc["nodes"]:
        if "skin" in node or "weights" in node:
            raise ValueError("Skinning and morph weights are unsupported")
        if "mesh" in node:
            mesh = doc["meshes"][node["mesh"]]
            if "weights" in mesh or any("targets" in p for p in mesh["primitives"]):
                raise ValueError("Morph geometry is unsupported")
        for child in node.get("children", []):
            if doc["nodes"][child].get("name") in TRACKS:
                raise ValueError("Moving pins must be root nodes")
        if node.get("name") in TRACKS and node.get("children"):
            raise ValueError("Moving pin descendants are unsupported")


def bound(blob, subdivisions=1, times_override=None):
    if type(subdivisions) is not int or subdivisions not in (1, 2, 4):
        raise ValueError("Expected 1, 2 or 4 subdivisions")
    source, _ = build()
    report = dict(schema="daedalus.web_workcell_static_sweep.v1",
                  source_sha256=hashlib.sha256(source).hexdigest(),
                  supplied_sha256=hashlib.sha256(blob).hexdigest(), subdivisions=subdivisions,
                  scope="Conservative surface-distance lower bounds for linear root translations "
                        "against the static scene. Zero is inconclusive. No solid containment, "
                        "other moving pairs, contact dynamics or service result.")
    try:
        rigid_scene(blob)
        scene = geometry(blob)
        fixed, _, motion = scene
        times = sample_times(motion, subdivisions)
        if times_override is not None:
            override = list(times_override)
            if (times is None or not 2 <= len(override) <= 17 or override != sorted(set(override))
                    or override[0] != 0 or override[-1] != 1
                    or not all(np.isfinite(t) and 0 <= t <= 1 for t in override)
                    or not set(times) <= set(override)):
                raise ValueError("Invalid aligned time grid")
            times = override
        if times is None or len(fixed) > 600_000:
            raise ValueError("Keyframe or static triangle budget exceeded")
        tree = SurfaceTree(fixed)
        gaps, samples = {}, []
        for t in times:
            _, pins = at_time(scene, t)
            for name in TRACKS:
                row = tree.gap(pins[name][1])
                if row["status"] != "measured":
                    raise ValueError("Triangle pair budget exceeded")
                gaps[name, t] = row["gap_mm"]
                samples.append(dict(node=name, time_s=t, gap_mm=row["gap_mm"]))
        intervals = []
        for name in TRACKS:
            _, keys, xyz = motion[name]

            def position(t):
                return np.array([np.interp(t, keys, xyz[:, i]) for i in range(3)])

            for a, b in zip(times, times[1:]):
                travel = float(np.linalg.norm(position(b)-position(a))*1000)
                lo, hi = gaps[name, a], gaps[name, b]
                intervals.append(dict(node=name, start_s=a, end_s=b, travel_mm=travel,
                                      start_gap_mm=lo, end_gap_mm=hi,
                                      lower_bound_mm=interval_bound(lo, hi, travel)))
        return dict(report, status="bounded", samples=samples, intervals=intervals,
                    minimum_lower_bound_mm=min(r["lower_bound_mm"] for r in intervals))
    except (ValueError, KeyError, IndexError, TypeError) as exc:
        return dict(report, status="unresolved", reason=str(exc))


@lru_cache(maxsize=3)
def baseline(subdivisions):
    source, _ = build()
    return bound(source, subdivisions)


def compare(blob, subdivisions=1):
    ref, actual = baseline(subdivisions), bound(blob, subdivisions)
    return dict(schema="daedalus.web_workcell_static_sweep_comparison.v1",
                source_sha256=ref["source_sha256"], supplied_sha256=actual["supplied_sha256"],
                status="bounded" if ref["status"] == actual["status"] == "bounded" else "unresolved",
                source=ref, supplied=actual)


def controls():
    return dict(schema="daedalus.web_workcell_static_sweep_controls.v1",
                coarse=baseline(1), refined=baseline(4))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("candidate", type=Path, nargs="?")
    p.add_argument("--subdivisions", type=int, choices=(1, 2, 4), default=1)
    args = p.parse_args()
    report = compare(args.candidate.read_bytes(), args.subdivisions) if args.candidate else controls()
    print(json.dumps(report, indent=2, allow_nan=False))
