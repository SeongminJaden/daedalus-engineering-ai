"""Optimize bounded integer task counts using archived held-torque moments."""
import json
import math
from fractions import Fraction

from . import embodiment_annular_mix_margin as margin


SOURCE = ("embodiment-annular-mix-margin-v1.json",
          "4b0cdbbad4f92e9856a3b19413fd048d80386f594ddddf5bcf069de39b3eb115")
SCALES = {"original": Fraction(1), "tighter": Fraction(199, 200)}
SIZES = range(2, 33)


def best_counts(arbor, index, limits, size):
    if type(size) is not int or size not in SIZES:
        raise ValueError("Batch size must be an integer from 2 through 32")
    margin.inverse.check_limits(limits)
    margin.inverse.duty.envelope(arbor, index)
    times = [Fraction(p["duration_s"]) for p in (arbor, index)]
    axes = [(Fraction(a), Fraction(b), Fraction(limit)**2)
            for a,b,limit in zip(arbor["integral_nm2_s"], index["integral_nm2_s"], limits)]
    if any(cap == 0 and (a or b) for a,b,cap in axes):
        return None
    best = None
    for indexes in range(1, size):
        arbors = size - indexes
        time = arbors*times[0] + indexes*times[1]
        squared = max(((arbors*a+indexes*b)/(time*cap) for a,b,cap in axes if cap), default=Fraction(0))
        candidate = (squared, indexes)
        if best is None or candidate < best:
            best = candidate
    return best


def report(root=margin.inverse.duty.io.ROOT):
    io = margin.inverse.duty.io
    archived = io.read(root, *SOURCE)
    duty_ref = margin.inverse.SOURCE
    moments = io.read(root, *duty_ref)
    if archived["sources"][duty_ref[0]] != duty_ref[1] or archived["include_index_setup"] is not True:
        raise ValueError("Changed duty or setup protocol")
    options = {}
    options_exact = {}
    for key, record in archived["scenarios"]["point_endpoints"].items():
        m = moments["results"].get(key+"/with_index_setup")
        opts = [best_counts(m["arbor"], m["index"], archived["rms_limits_nm"], n)
                if m else None for n in SIZES]
        options_exact[key] = opts
        options[key] = dict(continuous=record["duty_only"], evidence_available=m is not None,
                            index_counts=[v[1] if v else None for v in opts],
                            minimum_multiplier=[math.sqrt(v[0]) if v else None for v in opts])
    scenarios = {}
    for name, records in archived["scenarios"].items():
        gates = {k: r["paired_task_gate"] for k,r in records.items()}
        scenario = dict(paired_task_gates=gates, budgets={})
        for label, scale in SCALES.items():
            winners = []
            statuses = []
            for i,_ in enumerate(SIZES):
                passing = []
                unknown = False
                for key, gate in gates.items():
                    v = options_exact[key][i]
                    if gate == "failed" or (v is not None and v[0] > scale**2):
                        continue
                    if not options[key]["evidence_available"] or gate == "unknown":
                        unknown = True
                    elif gate == "passed" and v is not None:
                        passing.append((v[0],key))
                winners.append(min(passing)[1] if passing else None)
                statuses.append("observed_feasible" if passing else "unknown" if unknown else "infeasible")
            scenario["budgets"][label] = dict(winners=winners, status=statuses)
        scenarios[name] = scenario
    return dict(schema="daedalus.annular-integer-batches.v1", sources=dict([SOURCE,duty_ref]),
                batch_sizes=list(SIZES), limits_nm=archived["rms_limits_nm"], include_index_setup=True,
                budget_multipliers={k:float(v) for k,v in SCALES.items()}, options=options, scenarios=scenarios,
                method="Arrays use batch_sizes order. Both counts must be positive; arbor count equals size minus index count. "
                       "Minimize largest axis RMS divided by its original cap. On ties within an option choose fewer indexing "
                       "instances; across passing options choose the lexically first option ID. Uniform budget scaling keeps "
                       "optimal counts unchanged. Feasibility compares exact squared ratios before rounding. Both archived "
                       "task gates must pass. Counts describe separately initialized movements and indexed setup; sequence, "
                       "reset/return time, idle and thermal effects remain unmeasured.")


if __name__ == "__main__":
    print(json.dumps(report(), sort_keys=True, indent=2, allow_nan=False))
