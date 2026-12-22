"""Join the arch stress and holding torque reports for a caller-defined static screen."""
import argparse
import json
import math
from pathlib import Path

from .embodiment_arch_origin_wall import middle


def indexed(rows, fields):
    result = {}
    for row in rows:
        key = tuple(row[field] for field in fields)
        if key in result:
            raise ValueError(f"Duplicate identity {key}")
        result[key] = row
    return result


def select(stress, torque, stress_limit_pa=None, joint_limits_nm=None):
    """Minimize worst stress and each joint's worst absolute holding torque over both policies."""
    lineage = ("sources", "checkpoint_sha256", "teacher_sha256", "task_id", "record_id", "split",
               "origin_m", "frame", "force_n", "free_couple_nm", "offset_from_tcp_m")
    if (stress["schema"] != "daedalus.arch_wrench_stress.v1" or
            torque["schema"] != "daedalus.arch_wrench_torque.v1" or
            any(stress[key] != torque[key] for key in lineage)):
        raise ValueError("Source lineage or wrench mismatch")
    limits = [stress_limit_pa, *([None] * 6 if joint_limits_nm is None else joint_limits_nm)]
    if len(limits) != 7 or any(x is not None and (not math.isfinite(x) or x < 0) for x in limits):
        raise ValueError("Expected nonnegative finite limits or missing values")
    names = ["peak_von_mises_pa", *torque["joint_names"]]
    if len(names) != 7 or len(set(names)) != 7:
        raise ValueError("Expected six distinct joint names")
    fields = ("wall_mm", "policy")
    structs, torques = (indexed(report["cases"], fields) for report in (stress, torque))
    roster = {(w, p) for w in (2, 3) for p in ("teacher", "clone")}
    if structs.keys() != roster or torques.keys() != roster:
        raise ValueError("Incomplete paired design/policy roster")
    results = []
    for wall in (2, 3):
        failures, missing, references = [], [], {}
        peaks = [None] * 7
        design = structs[wall, "teacher"]["design_sha256"]
        for policy in ("teacher", "clone"):
            a, b = structs[wall, policy], torques[wall, policy]
            if a["design_sha256"] != design or b["design_sha256"] != design or a["reference_sha256"] != b["reference_sha256"]:
                raise ValueError("Design or policy reference mismatch")
            references[policy] = a["reference_sha256"]
            left, right = (indexed(c["samples"], ("knot",)) for c in (a, b))
            if left.keys() != right.keys() or left.keys() != {(i,) for i in range(4)}:
                raise ValueError("Knot roster mismatch")
            for key in sorted(left):
                s, t = left[key], right[key]
                if s["q_rad"] != t["q_rad"]:
                    raise ValueError("Knot pose mismatch")
                if s["response"] is None or t["torques"] is None:
                    missing.append(dict(policy=policy, knot=s["knot"]))
                    continue
                demand = [s["response"]["peak_von_mises_pa"], *map(abs, t["torques"]["required_hold_nm"])]
                if len(demand) != 7 or any(not math.isfinite(x) or x < 0 for x in demand):
                    raise ValueError("Invalid stress or joint torque demand")
                for i, value in enumerate(demand):
                    peaks[i] = value if peaks[i] is None else max(value, peaks[i])
                    if limits[i] is not None and value > limits[i]:
                        failures.append(dict(policy=policy, knot=s["knot"], criterion=names[i],
                                             demand=value, limit=limits[i], q_rad=s["q_rad"]))
        complete = not missing and None not in limits
        status = "failed" if failures else ("feasible" if complete else "unassessed")
        results.append(dict(wall_mm=wall, design_sha256=design, references=references, status=status,
                            complete=complete, failures=failures, missing_knots=missing, peaks=dict(zip(names, peaks))))
    feasible = [r for r in results if r["status"] == "feasible"]

    def dominates(a, b):
        pairs = list(zip(a["peaks"].values(), b["peaks"].values()))
        return all(x <= y for x, y in pairs) and any(x < y for x, y in pairs)

    return dict(schema="daedalus.arch_wrench_selection.v1", lineage={k: stress[k] for k in lineage},
                report_sha256={"stress": middle.digest(stress), "torque": middle.digest(torque)},
                limits=dict(zip(names, limits)), cases=results,
                nondominated_feasible_walls_mm=[b["wall_mm"] for b in feasible if not any(dominates(a,b) for a in feasible)],
                scope="Sampled incremental external stress and gravity-plus-external holding torques. "
                      "Caller-defined limits. Seven lower-is-better peak demands; no material or motor qualification.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stress_report", type=Path)
    parser.add_argument("torque_report", type=Path)
    parser.add_argument("--stress-limit-pa", type=float)
    parser.add_argument("--joint-limits-nm", nargs=6, type=float)
    args = parser.parse_args()
    print(json.dumps(select(json.loads(args.stress_report.read_text()), json.loads(args.torque_report.read_text()),
                            args.stress_limit_pa, args.joint_limits_nm), indent=2, allow_nan=False))
