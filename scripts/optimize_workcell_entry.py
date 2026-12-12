"""Maximize the transverse error allowance by translating one pin entry."""
import argparse
import hashlib
import heapq
import json
import math
from pathlib import Path

import numpy as np

from scripts.compare_bushing_context import guided_margin_um
from scripts.measure_bushing_probe_tilt import bushings
from scripts.check_pin_plan_position_budget import check as frozen_plans


def search(meshes, pivot, slope, radius_mm, initial, datum, depth_um):
    stretch = math.hypot(1, *slope)

    def evaluate(x, z):
        distance = max(math.hypot(x, z), math.hypot(x + depth_um*slope[0], z + depth_um*slope[1]))
        slack = datum - distance
        origin = pivot + np.array([x, 0, z]) * 1e-6
        gap = min(guided_margin_um(mesh, origin, slope, radius_mm) for mesh in meshes)
        return min(gap, slack/stretch), min(gap, slack)

    best, _ = evaluate(*initial)
    if best <= 0:
        raise ValueError("Expected feasible starting offset")
    witness = initial
    # Any positive solution lies inside the datum disk. Clearance and
    # datum slack are each 1-Lipschitz under XZ translation in micrometres.
    upper = evaluate(0, 0)[1] + math.sqrt(2)*datum
    queue = [(-upper, 0., 0., datum)]
    while -queue[0][0] > best + .05:
        _, cx, cz, half = heapq.heappop(queue)
        half /= 2
        for dx in (-half, half):
            for dz in (-half, half):
                x, z = cx + dx, cz + dz
                low, high = evaluate(x, z)
                if low > best:
                    best, witness = low, [x, z]
                heapq.heappush(queue, (-(high + math.sqrt(2)*half), x, z, half))
    rounded = [round(v) for v in witness]
    return dict(entry_xz_um=witness, lower_um=best, upper_um=-queue[0][0],
                rounded_xz_um=rounded, rounded_lower_um=evaluate(*rounded)[0])


def check(geometry, evidence):
    target = "bushing-3-4"
    budgets = frozen_plans(evidence)
    ring = json.loads((evidence / "workcell-web-400-ring-alignment.json").read_text())
    depth = json.loads((evidence / "workcell-web-400-two-face-diameters.json").read_text())["depth_mm"]
    sites = {row["name"]: row for row in ring["bushings"]}
    meshes = []
    for name in ("workcell.glb", "decoded.glb"):
        path = geometry / name
        if hashlib.sha256(path.read_bytes()).hexdigest() != ring["sha256"][name]:
            raise ValueError("Unexpected job 400 mesh")
        meshes.append(bushings(path)[target])
    results = []
    for plan in budgets["plans"]:
        row = next(r for r in plan["sites"] if r["target"] == target)
        others = [r for r in plan["sites"] if r["target"] != target]
        fit = search(meshes, np.array(sites[target]["pivot_m"]),
                     sites[row["reference"]]["export"]["slope_xz"],
                     (plan["nominal_mm"] + budgets["od_plus_um"]/1000)/2,
                     row["entry_xz_um"], budgets["datum_limit_um"], depth*1000)
        for side in ("lower", "upper"):
            remaining = min(min(r["clearance_limit_um"], r[f"datum_{side}_um"]) for r in others)
            fit[f"plan_{side}_um"] = min(remaining, fit[f"{side}_um"])
        results.append(dict(nominal_mm=plan["nominal_mm"], reference=row["reference"], **fit))
    return dict(job=400, target=target, mesh_sha256=ring["sha256"], results=results)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("geometry", type=Path)
    parser.add_argument("evidence", type=Path)
    args = parser.parse_args()
    print(json.dumps(check(args.geometry, args.evidence), indent=2, allow_nan=False))
