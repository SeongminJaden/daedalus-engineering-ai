"""Minimize a common joint RMS budget multiplier over continuous task-count mixes."""
import json
import math
from fractions import Fraction

from . import embodiment_annular_mix_limits as inverse


SOURCE = ("embodiment-annular-mix-limits-v1.json",
          "39c50483048bffee93884c5ad7cb6d8b6dddc3a710507a8d39ac6a6ff0e20220")


def minimum(arbor, index, limits):
    inverse.check_limits(limits)
    inverse.duty.envelope(arbor, index)  # Also checks duration and squared-integral domains.
    durations = [Fraction(p["duration_s"]) for p in (arbor, index)]
    lo, hi = Fraction(0), Fraction(1)
    lines = {}
    for j, cap in enumerate(limits):
        a, b = [Fraction(p["integral_nm2_s"][j])/t for p, t in zip((arbor, index), durations)]
        if cap == 0:
            if a > 0:
                lo = Fraction(1)
            if b > 0:
                hi = Fraction(0)
        else:
            scale = Fraction(cap)**2
            lines[j+1] = (a/scale, (b-a)/scale)
    if lo > hi:
        return None
    # The largest squared utilization is piecewise linear in indexing active-time share.
    knots = {lo, hi}
    for j, (a, slope) in lines.items():
        for k, (b, other) in lines.items():
            if j < k and slope != other:
                crossing = (b-a)/(slope-other)
                if lo < crossing < hi:
                    knots.add(crossing)
    def values(x):
        return {j: a+s*x for j, (a,s) in lines.items()}
    heights = {x: max(values(x).values(), default=Fraction(0)) for x in knots}
    best = min(heights.values())
    winners = sorted(x for x, y in heights.items() if y == best)
    def count_fraction(x):
        return float(x*durations[0]/((1-x)*durations[1]+x*durations[0]))
    first, last = winners[0], winners[-1]
    return dict(minimum_multiplier=math.sqrt(best),
                optimal_index_count_fraction=[count_fraction(first), count_fraction(last)],
                limiting_axes_at_lowest_fraction=[j for j,v in values(first).items() if v == best],
                zero_limit_axes=[j+1 for j,cap in enumerate(limits) if cap == 0])


def report(root=inverse.duty.io.ROOT):
    io = inverse.duty.io
    decision = io.read(root, *SOURCE)
    moments = io.read(root, *inverse.SOURCE)
    if decision["sources"][inverse.SOURCE[0]] != inverse.SOURCE[1] or decision["include_index_setup"] is not True:
        raise ValueError("Incompatible duty protocol")
    caps = decision["rms_limits_nm"]
    results = {}
    for name, cases in decision["scenarios"].items():
        rows = {}
        for key, case in cases.items():
            m = moments["results"].get(key+"/with_index_setup")
            duty = minimum(m["arbor"], m["index"], caps) if m is not None else None
            gate = case["paired_task_gate"]
            if gate == "failed" or (m is not None and duty is None):
                status = "infeasible"
            elif gate != "passed" or m is None:
                status = "unknown"
            else:
                status = "observed_minimum"
            rows[key] = dict(paired_task_gate=gate, status=status, duty_only=duty,
                             eligible_multiplier=duty["minimum_multiplier"] if status == "observed_minimum" else None)
        results[name] = rows
    return dict(schema="daedalus.annular-mix-margin.v1", sources=dict([SOURCE,inverse.SOURCE]),
                rms_limits_nm=caps, include_index_setup=True, precision_caps=decision["precision_caps"],
                scenarios=results, method="Minimize the largest ratio of joint RMS to its registered cap. "
                "Evaluate all pairwise squared-ratio crossings and endpoints in indexing active-time share; "
                "convert the complete minimizer interval to task-count fraction. "
                "Exact rational comparisons precede output rounding. A failed task gate cannot be repaired "
                "by scaling RMS limits. These simulated active phases exclude reset, return and idle time. "
                "Thermal capability and achievable integer production schedules remain unassessed.")


if __name__ == "__main__":
    print(json.dumps(report(), sort_keys=True, indent=2, allow_nan=False))
