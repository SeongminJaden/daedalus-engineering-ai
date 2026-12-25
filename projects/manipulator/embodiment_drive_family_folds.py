"""Blocked family cross-evaluation for two commissioned drives and two policy modes."""
import json
from . import embodiment_focus_ladder_transfer as focus

source, pooled, selector = focus.source, focus.pooled, focus.selection
FOCUS_SHA="0ef26c34d8b538f6817ffb5c6728d3f1a6a635ce5828e4b507ead5a4e9283f1e"
ARCHIVE=focus.ARCHIVE.with_name("embodiment-drive-family-folds-v1.json")
FAMILIES={"faceplate":2,"tooling_balls":2,"gasket":3,"focus_ladder":2}


def score(record,budgets,required):
    if record is None:
        return dict(status="unassessed",required=required,passed=None,reasons=["episode_missing"],unassessed=["episode_missing"])
    if len(record["marks"])!=required:
        raise ValueError("Incomplete mark roster")
    return selector.screen(record,(budgets["mass_kg"],budgets["requested_torque_nm"],budgets["stress_pa"]))


def choose(development, candidates, budgets):
    if not development:
        raise ValueError("Empty development set")
    rows={}
    for candidate in candidates:
        scores={name:score(by_candidate.get(candidate),budgets,FAMILIES[name]) for name,by_candidate in development.items()}
        rows[candidate]=scores
    eligible=[k for k,r in rows.items() if all(s["status"]=="eligible" for s in r.values())]
    choice=min(eligible,key=lambda k:(candidates[k]["mass_kg"],k.split("/")[-1]!="frozen",k),default=None)
    return dict(development_scores=rows,eligible=sorted(eligible),choice=choice)


def fold(groups,candidates,budgets,held_out):
    if set(groups)!=set(FAMILIES):
        raise ValueError("Different family roster")
    development={k:groups[k] for k in sorted(groups) if k!=held_out}
    result=choose(development,candidates,budgets)
    seal=source.digest([development,budgets,result])
    selected=result["choice"]
    transfer=score(groups[held_out].get(selected),budgets,FAMILIES[held_out]) if selected else None
    return dict(held_out=held_out,development_families=list(development),decision_sha256=seal,
                **result,held_out_choice_score=transfer)


def audit():
    pin=source.radial.previous.pinned
    old=pin(pooled.historical.ARCHIVE,pooled.gasket.HISTORY_SHA)
    gasket=pin(pooled.gasket.ARCHIVE,pooled.GASKET_SHA)
    ladder=pin(focus.ARCHIVE,FOCUS_SHA)
    pooled.historical.validate(old)
    pooled.gasket.validate(gasket)
    if ladder["selection_sha256"]!=old["selection_sha256"] or gasket["selection_sha256"]!=old["selection_sha256"]:
        raise ValueError("Changed selection lineage")
    groups={k:{} for k in FAMILIES}
    task_ids={}
    candidates={}
    def add(task,key,signature,marks,task_sha):
        if candidates.setdefault(key,signature)!=signature or task_ids.setdefault(task,task_sha)!=task_sha:
            raise ValueError("Different task, design, policy or release")
        if key in groups[task]:
            raise ValueError("Duplicate candidate episode")
        groups[task][key]=dict(mass_kg=signature["mass_kg"],marks=marks)
    def identity(drive,policy,arm,mass,inertia,start,commissioning):
        return dict(drive=drive,policy_sha256=policy,arm_sha256=arm,mass_kg=mass,
                    inertia_kg_m2=inertia,start_sha256=start,commissioning_traces=commissioning)
    for e in old["episodes"]:
        x=e["inputs"]
        sig=identity(x["drive"],x["policy_sha256"],x["arm_sha256"],x["mass_kg"],x["rotor_inertia_kg_m2"],x["start_sha256"],x["commissioning_traces"])
        add(x["task"],x["drive"]+"/"+x["policy"],sig,e["outputs"]["marks"],x["task_sha256"])
    for key,e in gasket["episodes"].items():
        x=e["inputs"]; release=gasket["commissioning_groups"][x["commissioning_group"]]
        sig=identity(x["drive"],x["policy_sha256"],x["arm_sha256"],x["mass_kg"],x["rotor_inertia_kg_m2"],release["release_sha256"],release["traces"])
        marks=[dict(status=m["status"],peak_requested_nm=m["requested_torque_nm"],peak_stress_pa=m["stress_pa"],trace_sha256=m["trace_sha256"]) for m in e["marks"]]
        add("gasket",key,sig,marks,x["task_group"])
    records,_=selector.summarize(ladder["task"])
    for k,r in records.items():
        original=ladder["task"]["cases"][r["drive"]]
        sig=identity(r["drive"],ladder["policy_sha256"],ladder["design_sha256"],r["mass_kg"],original["rotor_inertia_kg_m2"],r["start_sha256"],r["commissioning_traces"])
        add("focus_ladder",k,sig,r["marks"],ladder["task"]["task_sha256"])
    if len(set(task_ids.values()))!=len(FAMILIES):
        raise ValueError("Overlapping task identities")
    scenarios={}
    for old_choice in old["choices"]:
        name=old_choice["inputs"]["scenario"]; budgets=old_choice["inputs"]["budgets"]
        scenarios[name]=dict(budgets=budgets,folds={held:fold(groups,candidates,budgets,held) for held in FAMILIES})
    return dict(schema="daedalus.drive_family_folds.v1",role="retrospective_leave_one_family_out",
                sources=[pooled.gasket.HISTORY_SHA,pooled.GASKET_SHA,FOCUS_SHA],task_sha256=task_ids,
                candidates=candidates,required_marks=FAMILIES,observed_roster={k:sorted(v) for k,v in groups.items()},
                scenarios=scenarios)


if __name__=="__main__":
    print(pooled.historical.encoded(audit()),end="")
