"""Inverse count-fraction duty limits for a pair of separately initialized synthetic tasks."""
import json
from fractions import Fraction

from . import embodiment_annular_mix_duty as duty


SOURCE = ("embodiment-annular-mix-duty-v1.json",
          "edc2044cb50ef086b242316bfb3693c8aa1e45cdfe1669c047d854888e3f6aac")


def check_limits(limits):
    if (not isinstance(limits, (list, tuple)) or len(limits) != 6
            or any(not duty.finite(x) or x < 0 for x in limits)):
        raise ValueError("Supply six finite nonnegative RMS torque limits in N m")


def solve(arbor, index, limits):
    check_limits(limits)
    for phase in (arbor, index):
        if (not duty.finite(phase["duration_s"]) or phase["duration_s"] <= 0
                or not isinstance(phase["integral_nm2_s"], (list, tuple))
                or len(phase["integral_nm2_s"]) != 6
                or any(not duty.finite(x) or x < 0 for x in phase["integral_nm2_s"])):
            raise ValueError("Invalid duration or squared torque integral")
    lo, hi = Fraction(0), Fraction(1)
    axes = []
    for i, limit in enumerate(limits):
        # Residual at each pure task. Positive means the squared RMS exceeds the cap.
        a, b = [Fraction(p["integral_nm2_s"][i])-Fraction(limit)**2*Fraction(p["duration_s"])
                for p in (arbor, index)]
        if min(a, b) > 0:
            axes.append(None)
            continue
        lower = a/(a-b) if a > 0 else Fraction(0)
        upper = a/(a-b) if b > 0 else Fraction(1)
        lo, hi = max(lo, lower), min(hi, upper)
        axes.append([float(lower), float(upper)])
    feasible = None not in axes and lo <= hi
    return dict(interval=[float(lo), float(hi)] if feasible else None, axis_intervals=axes)


def assess(moments, outcomes, limits, *, include_setup=True):
    check_limits(limits)
    if type(include_setup) is not bool:
        raise ValueError("Specify whether to include indexing setup")
    out = {}
    for arm in duty.work.dataset.choice.LABELS:
        for ref in ("endpoint", "segmented"):
            key = f"{arm}/{ref}"
            row = moments.get(f"{key}/" + ("with_index_setup" if include_setup else "task_only"))
            gate = outcomes.get(key, {}).get("joint", "unknown")
            if gate not in ("passed", "failed", "unknown"):
                raise ValueError("Invalid paired task gate")
            solved = solve(row["arbor"], row["index"], limits) if row is not None else None
            if gate == "failed" or (solved is not None and solved["interval"] is None):
                status = "infeasible"
            elif gate == "unknown" or solved is None:
                status = "unknown"
            else:
                status = "feasible"
            out[key] = dict(status=status, paired_task_gate=gate, duty=solved,
                            eligible_interval=solved["interval"] if status == "feasible" else None)
    return out


def report(root=duty.io.ROOT):
    doc = duty.io.read(root, *SOURCE)
    ref = duty.work.SOURCE
    data = duty.io.read(root, *ref)
    if doc["sources"][ref[0]] != ref[1]:
        raise ValueError("Incompatible duty and precision evidence")
    limits = [.023, 3.30, 1.40, .020, .40, .001]
    results = {name: assess(doc["results"], data["decisions"][name]["outcomes"], limits)
               for name in ("point_endpoints", "arc_path", "arc_and_precise_arbor")}
    return dict(schema="daedalus.annular-mix-limits.v1", sources=dict([SOURCE, ref]), rms_limits_nm=limits,
                include_index_setup=True, precision_caps={k:{cap:data["decisions"][k][cap] for cap in
                ("arbor_caps","annular_caps")} for k in results}, scenarios=results,
                method="A fraction f of indexing instances is admissible on an axis when "
                       "(1-f)(I_arbor-L²T_arbor)+f(I_index-L²T_index)<=0. Axis intervals are closed and "
                       "intersected before rounding to JSON. Both task gates are mandatory even at f=0 or 1. "
                       "Indexing includes its approach and hold. Tasks are separately initialized; return, idle, "
                       "base commissioning and heat transfer are unobserved. Limits are illustrative joint-side budgets.")


if __name__ == "__main__":
    print(json.dumps(report(), indent=2, sort_keys=True, allow_nan=False))
