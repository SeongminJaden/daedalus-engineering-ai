"""Test lateral corrections at the one uncovered target in the job 400 tray plan."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

from scripts.compare_bushing_context import guided_margin_um
from scripts.measure_bushing_probe_tilt import bushings


def measure(directory, ring_record, plan_path):
    ring = json.loads(ring_record.read_text())
    plan = json.loads(plan_path.read_text())
    paths = [directory / n for n in ("workcell.glb", "decoded.glb")]
    hashes = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
    if (ring["sha256"] != hashes or plan["sha256"] != hashes or plan["job"] != 400
            or plan["ring_record_sha256"] != hashlib.sha256(ring_record.read_bytes()).hexdigest()):
        raise ValueError("Expected matching job 400 inputs and reference plan")
    tray, = (r for r in plan["trays"] if r["tray"] == 3)
    target, = tray["unreachable"]
    reference, = tray["plan"]["references"]
    rows = {r["name"]: r for r in ring["bushings"]}
    slope = rows[reference]["export"]["slope_xz"]
    pivot = np.array(rows[target]["pivot_m"])
    original, export = (bushings(p)[target] for p in paths)
    trials = []
    for x in range(-100, 101, 10):
        for z in range(-100, 101, 10):
            if x*x + z*z > 100**2:
                continue
            point = pivot + np.array([x, 0, z]) * 1e-6
            margins = [guided_margin_um(m, point, slope, ring["diameter_mm"] / 2)
                       for m in (original, export)]
            trials.append(dict(x_um=x, z_um=z, original_um=margins[0], export_um=margins[1],
                               worst_um=min(margins)))
    passing = [t for t in trials if t["worst_um"] > 0]
    closest = min(passing, key=lambda t: (t["x_um"]**2+t["z_um"]**2, -t["worst_um"]), default=None)
    return dict(sha256=hashes, plan_sha256=hashlib.sha256(plan_path.read_bytes()).hexdigest(), job=400,
                reference=reference, target=target, pivot_m=pivot.tolist(), slope_xz=slope,
                diameter_mm=ring["diameter_mm"], grid_spacing_um=10, disk_radius_um=100,
                sampled=len(trials), passing=len(passing), nearest_passing=closest,
                centered=next(t for t in trials if t["x_um"] == t["z_um"] == 0),
                best_sample=max(trials, key=lambda t: t["worst_um"]))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("directory", "ring_record", "plan"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    print(json.dumps(measure(args.directory, args.ring_record, args.plan), indent=2, allow_nan=False))
