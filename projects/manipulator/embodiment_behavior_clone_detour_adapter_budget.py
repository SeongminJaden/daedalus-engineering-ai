"""Combined end-adapter mass allowance after the sampled stock setbacks."""
import json
import math

from . import embodiment_behavior_clone_detour_section_clearance as prior

SETBACK = ("embodiment-behavior-clone-detour-setback-v1.json",
           "1013022858b502f714c3aaa3642c9dd8656556fdb4d9111d4c5ba36d5bd9619d")
WALL_TOL_MM = 0.1


def tube_mass_g(width_mm, height_mm, wall_mm, length_mm, density_kg_m3):
    values = (width_mm, height_mm, wall_mm, length_mm, density_kg_m3)
    if not all(math.isfinite(v) and v > 0 for v in values) or 2 * wall_mm >= min(width_mm, height_mm):
        raise ValueError("Expected a positive-length, open rectangular tube")
    area_mm2 = 2 * wall_mm * (width_mm + height_mm - 2 * wall_mm)
    return area_mm2 * length_mm * density_kg_m3 * 1e-6


def study():
    setback = prior.fb.dynamics.load(*SETBACK)
    grid = prior.fb.dynamics.load(*prior.SOURCE)
    candidates = {r["design_sha256"]: r for r in grid["candidates"] if not r["failed"]}
    density = prior.grid.beam.replay.structural.beam.RHO
    cap_g = grid["cap"]["forearm_mass_kg"] * 1000
    full_length = grid["length_m"] * 1000
    rows = []
    for design in setback["designs"]:
        if "design_sha256" not in design:  # Original outer envelope control has no single wall.
            continue
        candidate = candidates.pop(design["design_sha256"])
        dims = candidate["dimensions_mm"]
        stock = design["result"]
        length = stock["combined"]["remaining_length_mm"]
        if dims != design["dimensions_mm"] or not math.isclose(length, full_length - stock["elbow"]["trim_mm"] - stock["wrist"]["trim_mm"]):
            raise ValueError("Setback geometry mismatch")
        full_mass = tube_mass_g(*dims, full_length, density)
        if not math.isclose(full_mass, 1000 * candidate["metrics"]["forearm_mass_kg"], rel_tol=1e-12):
            raise ValueError("Archived baseline mass mismatch")
        cases = {}
        for label, delta in (("thin", -WALL_TOL_MM), ("nominal", 0), ("thick", WALL_TOL_MM)):
            t = dims[2] + delta
            mass = tube_mass_g(*dims[:2], t, length, density)
            cases[label] = dict(wall_mm=t, trimmed_tube_mass_g=mass, combined_allowance_g=cap_g-mass)
        rows.append(dict(design_sha256=design["design_sha256"], dimensions_mm=dims,
                         full_length_tube_mass_g=full_mass, remaining_length_mm=length,
                         cases=cases, minimum_combined_allowance_g=cases["thick"]["combined_allowance_g"]))
    if candidates:
        raise ValueError("Missing candidate setback")
    return prior.fb.bc.seal(dict(schema="daedalus.bc_detour_adapter_budget.v1",
        setback_source_sha256=SETBACK[1], section_grid_source_sha256=prior.SOURCE[1],
        material_id=grid["material_id"], density_kg_m3=density, cap_g=cap_g,
        illustrative_symmetric_wall_tolerance_mm=WALL_TOL_MM, candidates=rows,
        scope="Combined budget for both end adapters and all added hardware within the forearm mass cap. "
        "Uniform hollow rectangular stock, fixed outer dimensions, cut length and density. Illustrative wall variation "
        "changes the bore only; the thicker wall consumes more mass throughout this interval. No adapter solid, "
        "fastener, interface clearance, structural load path, manufacturing capability or coupled replay assessed."))


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, sort_keys=True, allow_nan=False))
