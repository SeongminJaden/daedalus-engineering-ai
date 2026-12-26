"""Rescreen the authenticated manifold design inputs with caller-defined inclusive budgets."""
import argparse
import math
from pathlib import Path

from . import embodiment_equivariant_wall_dataset as dataset

CAP_KEYS = {"mass_kg","stress_pa","requested_nm","elapsed_s"}
OBJECTIVES = {"mass":("mass_kg","stress_pa"), "stress":("stress_pa","mass_kg")}
DEFAULT_PATH = dataset.ROOT/"embodiment-equivariant-wall-dataset-v1.json"


def number(value):
    return type(value) in (int,float) and math.isfinite(value) and value>=0


def validate_caps(caps):
    if not isinstance(caps,dict) or set(caps)!=CAP_KEYS or not all(number(v) for v in caps.values()):
        raise ValueError("Supply four finite nonnegative caps: mass_kg, stress_pa, requested_nm and elapsed_s")


def score(design, required_marks, caps):
    unknown=[]
    failures=[]
    phases=[(k,design["commissioning"].get(k)) for k in ("movement","hold")]
    marks={m["index"]:m for m in design["marks"] or []}
    phases.extend((f"mark_{i+1}",marks.get(i)) for i in range(required_marks))
    peaks={"stress_pa":None,"requested_nm":None}
    witnesses={}
    observed_s=0.
    clock_complete=True
    for name,p in phases:
        if not p or p.get("status")!="passed":
            if p and p.get("status")=="failed":
                failures.append(name+"/failed")
            else:
                unknown.append(name+"/"+(p.get("status","missing") if p else "missing"))
        if p:
            failures.extend(name+"/"+k for k in p.get("failed_gates",[]))
            failures.extend(name+"/"+k for k,v in (p.get("gates") or {}).items() if v is False)
        metrics=(p or {}).get("metrics") or {}
        duration=metrics.get("observed_s")
        if number(duration):
            observed_s+=duration
        else:
            clock_complete=False
            unknown.append(name+"/observed_s")
        for key,peak in peaks.items():
            value=metrics.get(key)
            if not number(value):
                unknown.append(name+"/"+key)
            elif peak is None or value>peak:
                peaks[key]=value
                witnesses[key]=name
    mass=design.get("mass_kg")
    if not number(mass):
        unknown.append("mass_kg")
        mass=None
    metrics=dict(mass_kg=mass,elapsed_s=observed_s if clock_complete else None,**peaks)
    margins={k:caps[k]-v if v is not None else None for k,v in metrics.items()}
    failures.extend(k for k,v in margins.items() if v is not None and v<0)
    if not clock_complete and observed_s>caps["elapsed_s"]:
        failures.append("elapsed_s_observed_prefix")
    return dict(status="ineligible" if failures else "unknown" if unknown else "feasible",
                metrics=metrics,margins=margins,witnesses=witnesses,failures=sorted(set(failures)),
                missing=sorted(set(unknown)),observed_s=observed_s)


def decide(packet,caps,objective):
    if dataset.prior.digest(packet)!=dataset.INPUT_SHA or packet.get("role")!="design_selection":
        raise ValueError("Selection partition digest or role mismatch")
    validate_caps(caps)
    if objective not in OBJECTIVES:
        raise ValueError("Objective must be mass or stress")
    scores={w:score(d,len(packet["task"]["goals_mm"]),caps) for w,d in packet["designs"].items()}
    eligible=[w for w,s in scores.items() if s["status"]=="feasible"]
    chosen=min(eligible,key=lambda w:(*(scores[w]["metrics"][k] for k in OBJECTIVES[objective]),w),default=None)
    body=dict(caps=caps,objective_order=[*OBJECTIVES[objective],"wall_id"],scores=scores,choice=chosen,
              status="selected" if chosen else "abstained",selection_inputs_sha256=dataset.INPUT_SHA,
              model_sha256=packet["model_sha256"],family=packet["family"],source_role=packet["original_role"])
    return dict(body=body,sha256=dataset.prior.digest(body))


def load(path):
    return dataset.pinned(path,dataset.EXPORT_SHA)["selection_inputs"]


def examples(packet):
    registered=dict(packet["caps"])
    relaxed=dict(registered,stress_pa=97000.)
    cases=[("registered",registered,"stress"),("relaxed_mass_first",relaxed,"mass"),
           ("relaxed_stress_first",relaxed,"stress"),("tight_torque",dict(registered,requested_nm=3.93),"mass")]
    receipts={k:decide(packet,caps,obj) for k,caps,obj in cases}
    baseline=dataset.choose(packet)
    reconstructed=receipts["registered"]["body"]
    if (reconstructed["choice"]!=baseline["choice"] or any(
        (r["status"],r["metrics"],r["failures"])!=(baseline["scores"][w]["status"],baseline["scores"][w]["metrics"],
         baseline["scores"][w]["failed"]) for w,r in reconstructed["scores"].items())):
        raise ValueError("Registered decision parity failure")
    return dict(schema="daedalus.embodiment.wall_budget_consumer.v1",source_sha256=dataset.EXPORT_SHA,scenarios=receipts)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset",type=Path,default=DEFAULT_PATH)
    parser.add_argument("--objective",choices=tuple(OBJECTIVES))
    for key in sorted(CAP_KEYS):
        parser.add_argument("--"+key.replace("_","-"),dest=key,type=float)
    args=parser.parse_args()
    packet=load(args.dataset)
    caps={k:getattr(args,k) for k in CAP_KEYS}
    if args.objective is None and all(v is None for v in caps.values()):
        result=examples(packet)
    else:
        try:
            result=decide(packet,caps,args.objective)
        except ValueError as exc:
            parser.error(str(exc))
    print(dataset.prior.encoded(result),end="")


if __name__=="__main__":
    main()
