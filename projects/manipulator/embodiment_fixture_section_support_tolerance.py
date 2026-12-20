"""Screen one-sided manufacturing stiffness shortfalls using frozen sampled-load intervals."""
from fractions import Fraction
import json
import math

from .embodiment_fixture_section_ramp_phases import RAMP_SHA, ref
from .embodiment_fixture_section_ramp import STRUCTURE_SHA, TASK


def rounded(value, upward):
    x = float(value)
    if upward and Fraction(x) < value:
        return math.nextafter(x, math.inf)
    if not upward and Fraction(x) > value:
        return math.nextafter(x, -math.inf)
    return x


def check(bounds, nominal, shortfall):
    if not math.isfinite(nominal) or nominal <= 0 or not 0 <= shortfall < 1:
        raise ValueError("Expected positive nominal stiffness and fractional loss in [0,1)")
    retained = 1-Fraction(str(shortfall))
    endpoint = Fraction(nominal)*retained
    return {name: dict(effective_minimum_nm_rad=float(endpoint),
                       lower_margin_nm_rad=float(endpoint-lo),
                       passes=endpoint >= lo and (hi is None or nominal <= hi))
            for name,(lo,hi) in bounds.items()}


def screen(bounds, nominal, shortfall):
    at_nominal = check(bounds, nominal, 0)
    lo = max(x for x,_ in bounds.values())
    minimum = rounded(Fraction(lo)/(1-Fraction(str(shortfall))), True)
    previous = math.nextafter(minimum,-math.inf)
    sizing = check(bounds, minimum, shortfall)
    previous_sizing = check(bounds, previous, shortfall)
    return dict(nominal_nm_rad=nominal, required_effective_nm_rad=lo,
                governing=[name for name,(minimum_k,_) in bounds.items() if minimum_k==lo],
                maximum_supported_loss_fraction=rounded(1-Fraction(lo)/Fraction(nominal), False)
                    if all(r["passes"] for r in at_nominal.values()) else None,
                loss_cases={str(loss):check(bounds,nominal,loss) for loss in (0,.05,shortfall)},
                requested_loss_fraction=shortfall,
                minimum_nominal_nm_rad=minimum if all(r["passes"] for r in sizing.values()) else None,
                lower_bound_replay=sizing, previous_nominal_nm_rad=previous, previous_replay=previous_sizing)


def study():
    early = ref.frozen("embodiment-fixture-section-early-structure-v1.json", STRUCTURE_SHA)
    ramp = ref.frozen("embodiment-fixture-section-ramp-v1.json", RAMP_SHA)
    if early["budget_m"] != ramp["budget_m"]:
        raise ValueError("Displacement budgets differ")
    rows = {f'{r["task_id"]}/early/{r["velocity_phase"]}':r["structure"] for r in early["cases"]}
    rows[f"{TASK}/ramp/0.5"] = ramp["ramp"]["structure"]
    if len(rows)!=5 or not all(r["finite_solution"] for r in rows.values()):
        raise ValueError("Expected five qualified finite intervals")
    intervals = {key:(r["minimum_nm_rad"],r["maximum_nm_rad"]) for key,r in rows.items()}
    return dict(schema="daedalus.fixture_section_support_tolerance.v1",budget_m=early["budget_m"],
                source_sha256=[STRUCTURE_SHA,RAMP_SHA],intervals_nm_rad=intervals,
                **screen(intervals,2e6,.10),
                scope="One common root rotational stiffness, with independent scenario replay over the "
                      "full one-sided shortfall interval. Thresholds are archived binary floats and "
                      "shortfalls use decimal fractions. Five sampled rigid trajectories with one-way "
                      "compliance. No measured production or dynamic flexible-arm evidence.")


if __name__ == "__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
