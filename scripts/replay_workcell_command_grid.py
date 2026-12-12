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


def replay(geometry, evidence, *, global_phase=False):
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
        grids = [(pitch, 0, 0) for pitch in (0, 1, 5, 10, 20)]
        if global_phase:
            grids = [(pitch, px, pz) for pitch in (5, 10) for px in range(pitch) for pz in range(pitch)]
        for pitch, px, pz in grids:
            rows = []
            for row in plan["sites"]:
                target, reference = row["target"], row["reference"]
                shift = row["entry_xz_um"]
                if target == optimized["target"]:
                    if reference != correction["reference"]:
                        raise ValueError("Corrected entry uses a different reference")
                    shift = correction["entry_xz_um"]
                if global_phase:
                    # Round the absolute world command, then undo the site origin.
                    center = np.array(sites[target]["pivot_m"])[[0, 2]]*1e6
                    phase = np.array([px, pz])
                    x, z = phase + pitch*np.rint((center + shift - phase)/pitch) - center
                else:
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
                if not global_phase and pitch and trial["upper_um"] < 25:
                    # Any entry capable of 25 µm must lie within 80 - 25 µm
                    # of the CAD center. Enumerate all lattice points in that square.
                    n = math.floor((budgets["datum_limit_um"] - 25)/pitch)
                    candidates = [evaluate(i*pitch, k*pitch) for i in range(-n, n+1) for k in range(-n, n+1)]
                    trial["grid_search"] = dict(count=len(candidates),
                        best=max(candidates, key=lambda c: c["lower_um"]),
                        largest_upper_um=max(c["upper_um"] for c in candidates))
            if global_phase:
                results.append(dict(nominal_mm=nominal, pitch_um=pitch, phase_um=[px,pz],
                                    passed=sum(r["lower_um"] > 25 for r in rows),
                                    lower_um=min(r["lower_um"] for r in rows),
                                    upper_um=min(r["upper_um"] for r in rows)))
                continue
            results.append(dict(nominal_mm=nominal, pitch_um=pitch,
                                verified_at_25_um=sum(r["lower_um"] > 25 for r in rows),
                                excluded_at_25_um=[r["site"] for r in rows if r["upper_um"] < 25],
                                limiting=min(rows, key=lambda r: r["lower_um"])))
    if global_phase:
        summary = []
        for pitch in (5, 10):
            by_phase = {}
            for row in results:
                if row["pitch_um"] == pitch:
                    by_phase.setdefault(tuple(row["phase_um"]), []).append(row)
            best_phase = max(by_phase, key=lambda k: min(r["lower_um"] for r in by_phase[k]))
            summary.append(dict(pitch_um=pitch, sampled_phases=len(by_phase),
                common_passing_phases=[list(k) for k, rows in by_phase.items() if all(r["passed"] == 36 for r in rows)],
                passing_by_nominal_mm={str(plan["nominal_mm"]): sum(r["passed"] == 36 for rows in by_phase.values()
                                       for r in rows if r["nominal_mm"] == plan["nominal_mm"]) for plan in budgets["plans"]},
                best_common_witness=by_phase[best_phase]))
        return dict(job=400, mesh_sha256=ring["sha256"], grid_frame="world XZ", results=summary)
    return dict(job=400, mesh_sha256=ring["sha256"], results=results)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("geometry", type=Path)
    parser.add_argument("evidence", type=Path)
    parser.add_argument("--global-phase", action="store_true",
                        help="Sweep integer-micrometre origins of a shared world XZ grid")
    args = parser.parse_args()
    print(json.dumps(replay(args.geometry, args.evidence, global_phase=args.global_phase), indent=2, allow_nan=False))
