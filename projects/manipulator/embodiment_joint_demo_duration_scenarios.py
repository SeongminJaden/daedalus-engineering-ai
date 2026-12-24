"""Require the same frozen design, command mode and schedule to pass every named scenario."""
import argparse
import json

from . import embodiment_joint_demo_duration_decision as decision
from .embodiment_demo import _unique_fields

BASE = dict(max_goal_error_m=.025, min_timed_passes=2, max_torque_nm=4.,
            max_stress_pa=110000., max_deflection_m=.6e-6)
EXAMPLE = {"reference": BASE, "fine_position": BASE | {"max_goal_error_m": .001},
           "torque_budget": BASE | {"max_torque_nm": 3.7},
           "stress_budget": BASE | {"max_stress_pa": 95000.},
           "deflection_budget": BASE | {"max_deflection_m": .4e-6}}
OBJECTIVES = ("scheduled_duration_s", "terminal_error_m", *decision.DEMAND)


def frontier(rows):
    """Weakly improve every physical objective and every scenario's pass count; improve one strictly."""
    vectors = {}
    for row in rows:
        if row["robust_status"] == "pass":
            counts = [-v["timed_passes"] for _,v in sorted(row["by_scenario"].items())]
            vectors[row["option_id"]] = tuple(row[k] for k in OBJECTIVES) + tuple(counts)
    return sorted(name for name,x in vectors.items()
                  if not any(y != x and all(a<=b for a,b in zip(y,x,strict=True)) for y in vectors.values()))


def screen(path, scenarios):
    if not isinstance(scenarios,dict) or not 1<=len(scenarios)<=32:
        raise ValueError("Supply 1 to 32 named scenarios")
    if any(not isinstance(name,str) or not name.strip() or not isinstance(limits,dict) or set(limits)!=set(BASE)
           for name,limits in scenarios.items()):
        raise ValueError("Each named scenario requires all five limits")
    options = {}
    summary = {}
    for i, (name,limits) in enumerate(sorted(scenarios.items())):
        report = decision.screen(path, **limits)
        statuses = {}
        seen = set()
        for entry in report["options"]:
            key = entry["option_id"]
            if key in seen:
                raise ValueError("Duplicate option in scenario")
            seen.add(key)
            fields = ("option_id","design_sha256","parent_run_sha256",*OBJECTIVES,"issued_commands",
                      "termination","rejected_control")
            fixed = {k:entry[k] for k in fields}
            if i == 0:
                options[key] = dict(**fixed, by_scenario={})
            elif key not in options or any(options[key][k]!=v for k,v in fixed.items()):
                raise ValueError("Different candidate or source run across scenarios")
            options[key]["by_scenario"][name] = dict(status=entry["status"], checks=entry["checks"],
                timed_passes=entry["timed_passes"], timed_assessed=entry["timed_assessed"],
                initial=entry["initial"], timed=entry["timed"])
            statuses[entry["status"]] = statuses.get(entry["status"],0)+1
        if seen!=set(options):
            raise ValueError("Scenario option roster mismatch")
        summary[name] = dict(limits=limits,status_counts=statuses,nondominated=report["nondominated"])
    rows = list(options.values())
    for row in rows:
        by = row["by_scenario"]
        failed = [s for s,v in by.items() if v["status"]=="fail"]
        unknown = [s for s,v in by.items() if v["status"]=="unassessed"]
        row.update(failed_scenarios=failed,unassessed_scenarios=unknown,
                   robust_status="fail" if failed else "unassessed" if unknown else "pass")
    return dict(schema="daedalus.joint_demo_duration_scenarios.v1",parent_sha256=decision.PARENT_SHA,
                lineage=report["lineage"],duration_task_sha256=report["duration_task_sha256"],
                scenario_sha256=decision._digest(scenarios),scenarios=summary,options=rows,
                robust_nondominated=frontier(rows),hardware_feasibility="unassessed")


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("duration_report")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--example",action="store_true")
    group.add_argument("--scenarios",type=argparse.FileType("r"))
    args=parser.parse_args()
    scenarios=EXAMPLE if args.example else json.load(args.scenarios,object_pairs_hook=_unique_fields)
    print(json.dumps(screen(args.duration_report,scenarios),sort_keys=True,indent=2,allow_nan=False))
