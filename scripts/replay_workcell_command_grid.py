"""Replay 36 pin commands on a common tool-local XZ command grid."""
import argparse
import hashlib
import json
import math
from pathlib import Path

import numpy as np

from scripts.check_pin_plan_position_budget import check as frozen_plans
from scripts.compare_bushing_context import guided_margin_um
from scripts.measure_bushing_probe_tilt import bushings


def replay(geometry, evidence):
    budgets = frozen_plans(evidence)
    ring = json.loads((evidence / "workcell-web-400-ring-alignment.json").read_text())
    optimized = json.loads((evidence / "workcell-web-400-entry-optimization.json").read_text())
    depth = json.loads((evidence / "workcell-web-400-two-face-diameters.json").read_text())["depth_mm"]
    meshes = []
    for name in ("workcell.glb", "decoded.glb"):
        path = geometry / name
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        if not digest == ring["sha256"][name] == optimized["mesh_sha256"][name]:
            raise ValueError("Mesh differs from frozen job 400")
        meshes.append(bushings(path))
    sites = {row["name"]: row for row in ring["bushings"]}
    results = []
    for plan in budgets["plans"]:
        nominal = plan["nominal_mm"]
        correction = next(r for r in optimized["results"] if r["nominal_mm"] == nominal)
        radius = (nominal + budgets["od_plus_um"]/1000)/2
        for pitch in (0, 1, 5, 10, 20):
            rows = []
            for row in plan["sites"]:
                target, reference = row["target"], row["reference"]
                shift = row["entry_xz_um"]
                if target == optimized["target"]:
                    if reference != correction["reference"]:
                        raise ValueError("Corrected entry uses a different reference")
                    shift = correction["entry_xz_um"]
                x, z = [round(v/pitch)*pitch for v in shift] if pitch else shift
                slope = np.array(sites[reference]["export"]["slope_xz"])

                def evaluate(x, z):
                    pivot = sites[target]["pivot_m"] + np.array([x, 0, z])*1e-6
                    gap = min(guided_margin_um(mesh[target], pivot, slope, radius) for mesh in meshes)
                    face = max(math.hypot(x, z), math.hypot(*(np.array([x, z]) + depth*1000*slope)))
                    slack = budgets["datum_limit_um"] - face
                    return dict(site=target, command_um=[x, z], gap_um=gap,
                                lower_um=min(gap, slack/math.hypot(1, *slope)), upper_um=min(gap, slack))

                trial = evaluate(x, z)
                rows.append(trial)
                if pitch and trial["upper_um"] < 25:
                    # Any entry capable of 25 µm must lie within 80 - 25 µm
                    # of the CAD center. Enumerate all lattice points in that square.
                    n = math.floor((budgets["datum_limit_um"] - 25)/pitch)
                    candidates = [evaluate(i*pitch, k*pitch) for i in range(-n, n+1) for k in range(-n, n+1)]
                    trial["grid_search"] = dict(count=len(candidates),
                        best=max(candidates, key=lambda c: c["lower_um"]),
                        largest_upper_um=max(c["upper_um"] for c in candidates))
            results.append(dict(nominal_mm=nominal, pitch_um=pitch,
                                verified_at_25_um=sum(r["lower_um"] > 25 for r in rows),
                                excluded_at_25_um=[r["site"] for r in rows if r["upper_um"] < 25],
                                limiting=min(rows, key=lambda r: r["lower_um"])))
    return dict(job=400, mesh_sha256=ring["sha256"], results=results)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("geometry", type=Path)
    parser.add_argument("evidence", type=Path)
    args = parser.parse_args()
    print(json.dumps(replay(args.geometry, args.evidence), indent=2, allow_nan=False))
