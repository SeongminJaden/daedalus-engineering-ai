"""Paired wall selection across an offset-wrench case and a separate directional TCP force envelope."""
import argparse
import hashlib
import json
import math
from pathlib import Path

from . import embodiment_arch_wrench_torque as actuator
from .embodiment_arch_wrench_selection import indexed, middle, select

COMPLIANCE = Path(__file__).resolve().parents[2] / "docs/physical_ai/embodiment-arch-tcp-compliance-v1.json"
FILE_SHA = "1b95632ed5a05f30ac7adc6340780334ad0613f6e79bb5734e55f0551479a975"


def screen(stress, torque, compliance, stress_pa=None, limits_nm=None, displacement_m=None):
    if displacement_m is not None and (not math.isfinite(displacement_m) or displacement_m < 0):
        raise ValueError("Invalid displacement cap")
    result = select(stress, torque, stress_pa, limits_nm)
    shared = ("sources", "record_id", "task_id", "split", "teacher_sha256", "checkpoint_sha256")
    if (compliance["schema"] != "daedalus.arch_tcp_compliance.v1" or
            any(compliance[k] != stress[k] for k in shared) or compliance["force_bound_n"] != 1.):
        raise ValueError("Compliance lineage or force envelope mismatch")
    cells = indexed(compliance["samples"], ("wall_mm", "policy", "knot"))
    expected = {(c["wall_mm"], c["policy"], r["knot"]): (c, r)
                for c in stress["cases"] for r in c["samples"]}
    if cells.keys() != expected.keys():
        raise ValueError("Compliance knot roster mismatch")
    by_wall = {r["wall_mm"]: r for r in result["cases"]}
    name = "max_tcp_displacement_m"
    for row in result["cases"]:
        row["peaks"][name] = None
    for key in sorted(cells):
        new, (old, pose) = cells[key], expected[key]
        if (new["q_rad"] != pose["q_rad"] or
                any(new[k] != old[k] for k in ("design_sha256", "reference_sha256"))):
            raise ValueError("Compliance pose, design or reference mismatch")
        case = by_wall[key[0]]
        witness = dict(policy=key[1], knot=key[2], criterion=name)
        if new["response"] is None:
            case["missing_knots"].append(witness)
            continue
        demand = new["response"]["max_displacement_m"]
        if not math.isfinite(demand) or demand < 0:
            raise ValueError("Invalid TCP displacement demand")
        previous = case["peaks"][name]
        case["peaks"][name] = demand if previous is None else max(previous, demand)
        if displacement_m is not None and demand > displacement_m:
            case["failures"].append(dict(**witness, demand=demand, limit=displacement_m, q_rad=pose["q_rad"]))
    feasible = []
    for case in result["cases"]:
        case["complete"] = case["complete"] and displacement_m is not None and not case["missing_knots"]
        case["status"] = "failed" if case["failures"] else ("feasible" if case["complete"] else "unassessed")
        if case["status"] == "feasible":
            feasible.append(case)

    def dominates(a, b):
        keys = a["peaks"].keys()
        return (all(a["peaks"][k] <= b["peaks"][k] for k in keys)
                and any(a["peaks"][k] < b["peaks"][k] for k in keys))

    result["report_sha256"]["compliance"] = middle.digest(compliance)
    result["limits"][name] = displacement_m
    result.update(schema="daedalus.arch_three_limits.v1", directional_tcp_force_bound_n=1.,
                  nondominated_feasible_walls_mm=[b["wall_mm"] for b in feasible if not any(dominates(a,b) for a in feasible)],
                  scope="Conjunction over two separate static load cases at matched knots. Stress and holding torque "
                        "use the specified offset wrench. Displacement uses an arbitrary 1 N force at the TCP with "
                        "zero couple. Eight peak demands minimized. No combined-load or hardware qualification.")
    return result


def study(stress_pa=None, limits_nm=None, displacement_m=None):
    raw = COMPLIANCE.read_bytes()
    if hashlib.sha256(raw).hexdigest() != FILE_SHA:
        raise ValueError("Changed directional compliance archive")
    # Regenerate the original actuator report with its illustrative caps; screen rechecks raw demand.
    result = screen(actuator.archive.study(), actuator.study([3.]*6), json.loads(raw),
                    stress_pa, limits_nm, displacement_m)
    result["compliance_file_sha256"] = FILE_SHA
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stress-pa", type=float)
    parser.add_argument("--limits-nm", nargs=6, type=float)
    parser.add_argument("--displacement-m", type=float)
    args = parser.parse_args()
    print(json.dumps(study(args.stress_pa, args.limits_nm, args.displacement_m), indent=2, allow_nan=False))
