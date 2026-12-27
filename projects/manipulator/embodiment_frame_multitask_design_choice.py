"""Evidence-bound selection for two independent tasks from a common commissioned release."""
import argparse
import itertools
import json
import math
from . import embodiment_label_roll_evidence_choice as label

fmt=label.fmt
LABEL=("embodiment-label-roll-evidence-choice-v1.json","820a991e06876e1f9ab317fa35f1c30a0e76f142b866158cab32a4b9071229eb")
DRAIN=("embodiment-frame-drain-collar-transfer-v1.json","674d3b07adb0ca7f805b2ea304edfb3f2567f2439239ebee65c3b215da8dde03")
TASKS=("label_roll","drain_collar")
METHODS=("radial","hull")


def evidence(root=fmt.ROOT):
    archived=fmt.read(root,*LABEL)["evidence"]
    if fmt.encode(archived)!=fmt.encode(label.evidence(root)):
        raise ValueError("Different label evidence roster")
    doc=fmt.read(root,*DRAIN)
    p=doc["registration"]
    if (fmt.digest(p)!=doc["registration_sha256"] or p["model_sha256"]!=archived["model"]
            or p["design"]!=archived["design"] or p["rates_hz"]!=[32,256] or p["selected_method"]!="cube radial"):
        raise ValueError("Incompatible design, policy or clock")
    ref=label.ROOT_REF
    release=fmt.read(root,*ref)
    if p["sources"].get(ref[0])!=ref[1] or p["caps"]!=release["plan"]["caps"] or p["limits"]!=release["plan"]["limits"]:
        raise ValueError("Different commissioned protocol")
    run=doc["run"]
    start=release["release"]
    if (fmt.digest(run["trace"])!=run["trace_sha256"] or fmt.digest(start)!=p["release_sha256"]
            or any(run["trace"][0][k]!=v for k,v in start.items()) or
            not all(doc[k]["eligible"] for k in ("start_static","target_static")) or
            not doc["gate"]["admitted"] or set(doc["checks"])!=label.GATES or
            run["ticks"]!=p["ticks"] or doc["actions"]["radial"] is None or doc["actions"]["hull"] is not None):
        raise ValueError("Unverified drain-collar evidence")
    own,=(r for r in archived["options"] if r["payload_g"]==r["commissioned_g"]==150)
    if own["release_sha256"]!=p["release_sha256"] or run["trace_sha256"]==own["phase_metrics"]["task"]["trace"]:
        raise ValueError("Expected two distinct tasks from the same achieved release")
    # The archived label-roll queries validate identical cube hull/radial commands
    # at both represented releases; avoid duplicating either physical trace.
    static_name="embodiment-frame-diagonal-cube-transfer-v1.json"
    static=fmt.read(root,static_name,p["sources"][static_name])
    if static["rows"]["cube"]["hull"]!=static["rows"]["cube"]["radial"] or release["actions"]["hull"]!=release["actions"]["radial"]:
        raise ValueError("Label-roll policy methods did not share commands")
    drain=dict(payload_g=150,commissioned_g=150,ticks=p["ticks"],checks=doc["checks"],
               phase_metrics={**own["phase_metrics"],"task":dict(torque_nm=run["peak_requested_nm"],
                    stress_pa=run["stress_pa"],trace=run["trace_sha256"])},release_sha256=p["release_sha256"],
               source=DRAIN[1],error_m=run["trace"][-1]["error_m"])
    return dict(sources=dict((LABEL,DRAIN)),design=archived["design"],model=archived["model"],goals_m={
                "label_roll":archived["goal_m"],"drain_collar":p["geometry"]["goal_m"]},
                label_roll=archived["options"],drain_collar=[drain])


def decide(payload_g,deadlines,torque_nm,stress_pa,require_independent=True,*,design_sha256=None,methods=METHODS,root=fmt.ROOT):
    if (set(deadlines)!=set(TASKS) or type(require_independent)is not bool or not methods
            or not set(methods)<=set(METHODS) or len(methods)!=len(set(methods))
            or any(type(v) not in (int,float) or not math.isfinite(v) or v<=0
                   for v in (payload_g,torque_nm,stress_pa,*deadlines.values()))):
        raise ValueError("Expected two deadlines, valid methods and finite positive caps")
    e=evidence(root)
    design=e["design"]["arm_sha256"] if design_sha256 is None else design_sha256
    options=[]
    # Enumerate the two observed task clocks even when a task lacks one cell.
    for method,clocks in itertools.product(methods,itertools.product(label.CLOCKS,repeat=2)):
        task_rows=[[r for r in e[task] if r["payload_g"]==payload_g and r["ticks"]==ticks and
                    design==e["design"]["arm_sha256"] and (not require_independent or r["commissioned_g"]==payload_g)]
                   for task,ticks in zip(TASKS,clocks,strict=True)]
        # A conditional-only observation cannot close the independently commissioned cell.
        for rows in task_rows:
            if rows and all(r["commissioned_g"]!=payload_g for r in rows):
                rows.append(None)
        for pair in itertools.product(*(rows or [None] for rows in task_rows)):
            failed,missing=[],[]
            witnesses={}
            for task,ticks,row in zip(TASKS,clocks,pair,strict=True):
                if ticks/32>deadlines[task]:
                    failed.append(task+"_deadline")
                if row is None:
                    missing.append(task+"_matching_execution")
                    witnesses[task]=None
                    continue
                if task=="drain_collar" and method=="hull":
                    failed.append(task+"_policy_abstained")
                    witnesses[task]=dict(status="abstained",release=row["release_sha256"],trace=None)
                    continue
                phases=row["phase_metrics"]
                peaks={key:max(phases,key=lambda phase:phases[phase][key]) for key in ("torque_nm","stress_pa")}
                margin={k:cap-phases[peaks[k]][k] for k,cap in (("torque_nm",torque_nm),("stress_pa",stress_pa))}
                failed.extend(task+"_"+k for k,v in row["checks"].items() if v is not True)
                failed.extend(task+"_caller_"+k for k,v in margin.items() if v<0)
                witnesses[task]=dict(status="executed",release=row["release_sha256"],commissioned_g=row["commissioned_g"],
                                     trace=phases["task"]["trace"],limiting_phases=peaks,margins=margin)
            if all(pair) and pair[0]["release_sha256"]!=pair[1]["release_sha256"]:
                failed.append("incompatible_commissioning_releases")
            options.append(dict(method=method,ticks=dict(zip(TASKS,clocks,strict=True)),sum_task_s=sum(clocks)/32,
                                failed=failed,missing=missing,witnesses=witnesses,
                                status="ineligible" if failed else "unknown" if missing else "eligible"))
    feasible=[o for o in options if o["status"]=="eligible"]
    winner=min(feasible,key=lambda o:(o["sum_task_s"],tuple(o["ticks"].values()),o["method"])) if feasible else None
    return dict(query=dict(design=design,methods=methods,payload_g=payload_g,deadlines_s=deadlines,torque_nm=torque_nm,
                           stress_pa=stress_pa,require_independent=require_independent),sources=e["sources"],selected=winner,
                disposition="selected" if winner else "insufficient_evidence" if any(o["status"]=="unknown" for o in options)
                else "no_eligible_option",options=options)


def report():
    cases=[(150,2.,2.,3.7,92000),(150,1.5,2.,3.7,92000),(150,2.,1.5,3.7,92000),(125,2.,2.,3.7,92000),
           (150,2.,2.,3.7,90080)]
    return dict(schema="daedalus.multitask_design_choice.v1",evidence=evidence(),
                decisions=[decide(g,dict(label_roll=l,drain_collar=d),t,s) for g,l,d,t,s in cases],
                scope="Retrospective paired synthetic task evidence. Both tasks start separately at the same exact release. "
                      "Sum of movement times excludes commissioning, return and positioning. All original gates retained. "
                      "Unknown durations and designs are never interpolated. One arm assembly has observed evidence.")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--query",nargs=5,type=float,metavar=("PAYLOAD_G","LABEL_S","DRAIN_S","TORQUE_NM","STRESS_PA"))
    parser.add_argument("--allow-conditional",action="store_true")
    args=parser.parse_args()
    if args.query:
        g,l,d,t,s=args.query
        result=decide(g,dict(label_roll=l,drain_collar=d),t,s,not args.allow_conditional)
    else:
        result=report()
    print(fmt.encode(result).decode())
