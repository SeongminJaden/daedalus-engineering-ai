"""Retrospective robust selection for three task groups and common commissioned drives."""
import json
from . import embodiment_gasket_decision_dataset as gasket
from . import embodiment_cube_drive_dataset as historical

GASKET_SHA = "93bbcc8ed0f26948ff78deb4d31428e35ff1f853925296de99dbf3003058d6d5"
TASKS = {"faceplate":2, "tooling_balls":2, "gasket":3}


def assess(records, mass, budgets):
    unknown = []
    failed = []
    observed = []
    for task, required in TASKS.items():
        marks = records.get(task)
        if marks is None:
            unknown.append(task+"/missing_episode")
            continue
        if len(marks)!=required:
            raise ValueError("Changed task denominator")
        for i,m in enumerate(marks,1):
            mark = f"{task}/{i}"
            if m["status"]!="passed":
                failed.append(mark+"/"+m["status"])
            measured = m["trace_sha256"] is not None
            margins = {}
            for field, cap in (("torque_nm","requested_torque_nm"),("stress_pa","stress_pa")):
                value = m[field]
                margins[field] = None if value is None else budgets[cap]-value
                if value is None:
                    unknown.append(mark+"/"+field)
                elif margins[field]<0:
                    failed.append(mark+"/"+field)
            observed.append(dict(task=task,mark=i,status=m["status"],measured=measured,
                                 trace_sha256=m["trace_sha256"],margins=margins))
    if mass>budgets["mass_kg"]:
        failed.append("mass_kg")
    worst = {}
    for key in ("torque_nm","stress_pa"):
        rows = [r for r in observed if r["margins"][key] is not None]
        val = min((r["margins"][key] for r in rows),default=None)
        worst[key] = dict(margin=val,witnesses=[[r["task"],r["mark"]] for r in rows if r["margins"][key]==val])
    return dict(status="ineligible" if failed else "unassessed" if unknown else "eligible",
                required_marks=sum(TASKS.values()), observed_marks=sum(r["measured"] for r in observed),
                passed_marks=sum(r["status"]=="passed" for r in observed),mass_kg=mass,
                mass_margin_kg=budgets["mass_kg"]-mass,worst_observed=worst,failures=failed,
                missing=unknown,marks=observed)


def frontier(scores):
    def vector(r):
        return (r["mass_kg"],-r["worst_observed"]["torque_nm"]["margin"],-r["worst_observed"]["stress_pa"]["margin"])
    points = {key:vector(r) for key,r in scores.items() if r["status"]=="eligible"}
    return sorted(k for k,v in points.items() if not any(
        all(a<=b for a,b in zip(u,v)) and any(a<b for a,b in zip(u,v)) for u in points.values()))


def audit():
    pin = gasket.source.radial.previous.pinned
    old = pin(historical.ARCHIVE,gasket.HISTORY_SHA)
    new = pin(gasket.ARCHIVE,GASKET_SHA)
    historical.validate(old)
    gasket.validate(new)
    if old["selection_sha256"]!=new["selection_sha256"] or new["historical_dataset_sha256"]!=gasket.HISTORY_SHA:
        raise ValueError("Selection lineage mismatch")
    candidates, links, origins, ids = {}, {}, {}, {}
    for e in old["episodes"]:
        x=e["inputs"]
        key=x["drive"]+"/"+x["policy"]
        group=gasket.source.digest([x["drive"],x["start_sha256"],x["commissioning_traces"]])
        signature=[group,x["policy_sha256"],x["arm_sha256"],x["mass_kg"],x["rotor_inertia_kg_m2"]]
        if origins.setdefault(key,signature)!=signature:
            raise ValueError("Different geometry, policy, mass or release")
        candidates.setdefault(key,{})[x["task"]]=[dict(status=m["status"],trace_sha256=m["trace_sha256"],
            torque_nm=m["peak_requested_nm"],stress_pa=m["peak_stress_pa"]) for m in e["outputs"]["marks"]]
        ids[e["id"]]=key
        links.setdefault(key,{})[x["task"]]=e["id"]
    for key,e in new["episodes"].items():
        x=e["inputs"]
        if [x["commissioning_group"],x["policy_sha256"],x["arm_sha256"],x["mass_kg"],x["rotor_inertia_kg_m2"]]!=origins[key]:
            raise ValueError("Gasket case does not match historical design")
        candidates[key]["gasket"]=[dict(status=m["status"],trace_sha256=m["trace_sha256"],torque_nm=m["requested_torque_nm"],
                                        stress_pa=m["stress_pa"]) for m in e["marks"]]
        links[key]["gasket"]=e["id"]
    scenarios={}
    for previous in old["choices"]:
        name=previous["inputs"]["scenario"]
        budgets=previous["inputs"]["budgets"]
        frozen=ids.get(previous["outputs"]["chosen_development_episode"])
        scores={k:assess(v,origins[k][3],budgets) for k,v in candidates.items()}
        pareto=frontier(scores)
        scenarios[name]=dict(budgets=budgets,development_choice=frozen,
            development_choice_robust_status=scores[frozen]["status"] if frozen else None,scores=scores,
            pareto=pareto,lightest_robust_choice=min(pareto,key=lambda k:(origins[k][3],k),default=None))
    return dict(schema="daedalus.multitask_drive_choice.v1",role="retrospective_selection",
                source_sha256=[gasket.HISTORY_SHA,GASKET_SHA],task_denominators=TASKS,
                development_selection_sha256=old["selection_sha256"],episode_ids=links,scenarios=scenarios,
                commissioning_groups={k:v[0] for k,v in origins.items()})


if __name__=="__main__":
    print(historical.encoded(audit()),end="")
