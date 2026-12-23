"""Robust screening of a bounded upward error in the directional TCP force magnitude."""
import argparse
import hashlib
import json
import math

from . import embodiment_arch_three_limits as base

PARENT = base.COMPLIANCE.with_name("embodiment-arch-three-limits-v1.json")
PARENT_SHA = "8b7efdf16a34e07dd3650468155e5d9b6959d4bab1d3595c5ac268bea80ade01"


def read_pinned(path, sha):
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != sha:
        raise ValueError(f"Source digest mismatch: {path.name}")
    return json.loads(raw)


def evaluate(upper_increase_fraction=None):
    if upper_increase_fraction is not None and (not math.isfinite(upper_increase_fraction) or upper_increase_fraction < 0):
        raise ValueError("Expected a finite nonnegative relative load increase")
    original = read_pinned(PARENT, PARENT_SHA)
    compliance = read_pinned(base.COMPLIANCE, base.FILE_SHA)
    if original["report_sha256"]["compliance"] != base.middle.digest(compliance):
        raise ValueError("Parent does not use this compliance evidence")
    cap = original["limits"]["max_tcp_displacement_m"]
    nominal = original["directional_tcp_force_bound_n"]
    if nominal != compliance["force_bound_n"] or nominal != 1.:
        raise ValueError("Unsupported nominal force")
    upper = None if upper_increase_fraction is None else nominal * (1 + upper_increase_fraction)
    designs = []
    for old in original["cases"]:
        wall = old["wall_mm"]
        samples = [r for r in compliance["samples"] if r["wall_mm"] == wall]
        slopes = [r["response"]["max_displacement_m"]/nominal for r in samples]
        critical = cap / max(slopes)
        failures = [f for f in old["failures"] if upper is None or f["criterion"] != "max_tcp_displacement_m"]
        if upper is not None:
            for r, slope in zip(samples, slopes):
                if slope > 0 and upper > cap / slope:
                    failures.append(dict(criterion="max_tcp_displacement_m", policy=r["policy"], knot=r["knot"],
                                         demand=slope*upper, limit=cap, q_rad=r["q_rad"]))
        complete = old["complete"] and upper is not None
        peaks = {**old["peaks"], "max_tcp_displacement_m": max(slopes)*upper if upper is not None else None}
        designs.append(dict(wall_mm=wall, design_sha256=old["design_sha256"], references=old["references"],
                            nominal_status=old["status"], worst_case_peaks=peaks, displacement_boundary_n=critical,
                            status="failed" if failures else ("feasible" if complete else "unassessed"),
                            failures=failures))
    # Each feasible wall has the same positive displacement multiplier. Dominance between any
    # two surviving walls therefore equals their original demand-vector dominance.
    feasible = [d for d in designs if d["status"] == "feasible"]
    def dominates(a,b):
        x, y = a["worst_case_peaks"], b["worst_case_peaks"]
        return all(x[k] <= y[k] for k in x) and any(x[k] < y[k] for k in x)
    return dict(schema="daedalus.arch_force_uncertainty.v1", parent_file_sha256=PARENT_SHA,
                compliance_file_sha256=base.FILE_SHA, lineage=original["lineage"], fixed_limits=original["limits"],
                nominal_force_n=nominal, upper_force_n=upper, increase_fraction=upper_increase_fraction,
                nominal_frontier_mm=original["nondominated_feasible_walls_mm"], cases=designs,
                robust_frontier_mm=[b["wall_mm"] for b in feasible if not any(dominates(a,b) for a in feasible)],
                scope="Upper endpoint is worst by linear elasticity for any force direction in the TCP force ball. "
                      "The separate offset force/couple for stress and holding torque remains fixed. "
                      "Archived synthetic knots only; no distribution or physical tolerance.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--upper-increase-fraction", type=float)
    print(json.dumps(evaluate(parser.parse_args().upper_increase_fraction), indent=2, allow_nan=False))
