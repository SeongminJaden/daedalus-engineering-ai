"""Build the v1 paired development benchmark from two digest-locked design archives."""
from decimal import Decimal
from itertools import product
import json

from .embodiment_fixture_section_wall_tradeoff import select
from .embodiment_fixture_section_wall_recovery import TRADE_SHA, ref

FINAL_SHA = "f85e17fe5cefbf230eb00f03a56af8f77e2fec72801e59e3cf1a3571635270bc"
CONDITIONS = set(product((1, 2), (-20, 0, 20), (0., .5)))
DESIGNS = set(product((5.90, 6.10), (3, 4)))


def design_id(wall, updates):
    return f"wall-{wall:.2f}mm-updates-{updates}"


def pack(trade, final):
    if trade["split"] != "development" or final["split"] != "development" or TRADE_SHA not in final["source_sha256"]:
        raise ValueError("Expected paired development sources with shared ancestry")
    if len(trade["designs"]) != 4 or {(d["actual_wall_mm"],d["updates"]) for d in trade["designs"]} != DESIGNS:
        raise ValueError("Incorrect design roster")
    designs, records = [], []
    for source in sorted(trade["designs"], key=lambda d:(d["actual_wall_mm"],d["updates"])):
        wall, n = source["actual_wall_mm"], source["updates"]
        label = design_id(wall, n)
        cases = list(source["cases"])
        if wall == 5.90:
            cases = [r for r in cases if r["station"] == 1] + final["recovered_station02_cases"][str(n)]
        paired = set()
        for r in sorted(cases,key=lambda r:(r["station"],r["indicated_mm"],r["velocity_phase"])):
            error = (Decimal(str(r["indicated_mm"])) - Decimal(str(wall))) * 1000
            key = (r["station"], error, r["velocity_phase"])
            if key not in CONDITIONS or key in paired:
                raise ValueError("Unexpected or duplicate station, reading error or phase")
            paired.add(key)
            condition = f"panel_rows-{r['station']:02d}/wall-error-{int(error):+d}um/phase-{r['velocity_phase']:g}"
            digest = FINAL_SHA if wall == 5.90 and r["station"] == 2 else TRADE_SHA
            records.append(dict(record_id=f"{label}/{condition}", design_id=label, condition_id=condition,
                                indicated_wall_error_um=int(error), source_sha256=digest, **r))
        if paired != CONDITIONS:
            raise ValueError("Missing paired condition")
        designs.append(dict(source,design_id=label,cases=cases))
    return designs, records


def evaluate(designs,mass,cap):
    def outcome(subset):
        decision = select(subset,mass,cap,[1,2])
        winners = [design_id(w,n) for w,n in decision["selected_verified"]]
        qualified = [r for r in decision["checks"] if r["status"]=="verified"]
        return dict(status="verified" if qualified else "unassessed" if decision["unresolved_competitors"] else "infeasible",
                    selected=winners, worst_rms_m=min((r["worst_rms_m"] for r in qualified),default=None),
                    candidates=[dict(design_id=design_id(*r["design"]),status=r["status"],cap_failures=r["cap_failures"],
                                     failed_cases=r["failed_cases"],unassessed_cases=r["unassessed_cases"]) for r in decision["checks"]])
    joint = outcome(designs)
    baselines = []
    for field,values in (("actual_wall_mm",(5.90,6.10)),("updates",(3,4))):
        for v in values:
            fixed = outcome([d for d in designs if d[field]==v])
            gap = None if fixed["worst_rms_m"] is None else fixed["worst_rms_m"] - joint["worst_rms_m"]
            baselines.append(dict(fixed_input=field,fixed_value=v,excess_worst_rms_m=gap,**fixed))
    return dict(mass_cap_kg=mass,nominal_stiffness_cap_nm_rad=cap,joint=joint,fixed_baselines=baselines)


def study():
    sources = [("embodiment-fixture-section-wall-tradeoff-v1.json",TRADE_SHA),
               ("embodiment-fixture-section-wall-four-high-v1.json",FINAL_SHA)]
    trade, final = (ref.frozen(name,sha) for name,sha in sources)
    designs, records = pack(trade,final)
    scenarios = []
    for r in final["decisions"]:
        result = evaluate(designs,r["mass_cap_kg"],r["nominal_cap_nm_rad"])
        if result["joint"]["selected"] != [design_id(w,n) for w,n in r["final_both_stations"]["selected_verified"]]:
            raise ValueError("Joint selection disagrees with the frozen two-station ranking")
        scenarios.append(result)
    return dict(schema="daedalus.embodiment_design_benchmark.v1",split="development",
                sources=[dict(file=n,sha256=s) for n,s in sources],
                pairing="Same station, indicated-minus-actual wall error and estimator velocity grid origin across designs.",
                criteria=dict(max_displacement_m=final["budget_m"],support_loss_fraction=final["loss_fraction"],
                              minimum_effective_stiffness_margin_nm_rad=final["required_effective_margin_nm_rad"],
                              objective="Minimize worst transfer position RMS over the twelve conditions after qualification."),
                designs=[{k:v for k,v in d.items() if k!="cases"} for d in designs],records=records,scenarios=scenarios,
                scope="Synthetic development evidence only. Forearm link mass excludes support hardware. Each schedule "
                      "uses its previously sized support for that wall. Comparisons score the same development cases "
                      "used for selection. A finite upper witness can certify a rating without identifying the true upper endpoint.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
