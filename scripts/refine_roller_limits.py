"""Repair assignments that missed the quarter-step grid and test at three-quarter steps."""
import json
from pathlib import Path

from scripts.plan_roller_restoration import optimize, replay
from scripts.roller_error_limits import validate


def window_code(center, chosen):
    return sum(weight for i, weight in zip(range(center-1, center+2), (4, 2, 1)) if i in chosen)


def refine(costs, limit, evaluate):
    """Add one measured local constraint per failed candidate until a feasible plan is optimal."""
    lower = [row.copy() for row in costs]
    attempts = []
    while True:
        peak, chosen = next(plan for plan in optimize(lower) if plan[0] <= limit)
        observed = evaluate(chosen)
        attempts.append(dict(selected=chosen, lower_peak=peak, **observed))
        if observed["peak"] <= limit:
            return dict(limit=limit, selected=chosen, minimum=len(chosen), attempts=attempts,
                        selection_peak=max(replay(costs, chosen)["peak"], observed["peak"]))
        center = observed["center"]
        code = window_code(center, chosen)
        if lower[center-1][code] >= observed["peak"]:
            raise ValueError("Repeated failed local assignment")
        lower[center-1][code] = observed["peak"]


def measure(data):
    def read(name):
        return json.loads((data / f"workcell-web-400-{name}.json").read_text())

    record, prior = read("restoration-costs"), read("error-limits")
    costs = [[max(a, b) for a, b in zip(x, y, strict=True)]
             for x, y in zip(record["grid"], record["midpoints"], strict=True)]
    plans = []
    for row in prior["limits"]:
        if row["validation"]["passed"]:
            continue
        def evaluate(chosen):
            if list(chosen) == row["selected"]:
                return row["validation"]
            candidate = dict(selected=chosen, limit=row["limit"])
            validate(data, record, [candidate])
            return candidate["validation"]
        plans.append(refine(costs, row["limit"], evaluate))
    controls = [dict(limit=p["limit"], selected=p["attempts"][0]["selected"]) for p in plans]
    validate(data, record, plans+controls, offset=.75)
    for plan, control in zip(plans, controls, strict=True):
        plan["prior_validation"] = control["validation"]
    return dict(job=record["job"], selection_offsets_deg=[0., .625, 1.25],
                validation_offset_deg=1.875, step_deg=record["step_deg"], plans=plans)


if __name__ == "__main__":
    print(json.dumps(measure(Path("docs/physical_ai")), indent=2, allow_nan=False))
