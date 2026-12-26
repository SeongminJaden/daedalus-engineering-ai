"""Choose among recorded indicator designs using explicit time budgets and sampled wall coverage."""
import argparse
from hashlib import sha256
import json
import math
from pathlib import Path
from .embodiment_section_split_decision import digest, encoded

ROOT = Path(__file__).resolve().parents[2]/"docs/physical_ai"
PINS = {
    "embodiment-indicator-loaded-commission-v1.json":"06a1ab61c01d7299edb012d60b50efa7db112a6ec959b228443f13290f2fcaa6",
    "embodiment-indicator-intermediate-wall-v1.json":"fadf83d8d836dcd15a3a585644e2911ebf80834bffc84c1ee3c846b9ffb971fb",
    "embodiment-indicator-lower-tolerance-v1.json":"d49f810223faefe430ba3b99fd3e967d1819766a97e054d9595562f70d0f7bbc",
    "embodiment-indicator-load-retiming-v1.json":"b4a6c9acc6dd7069124a96bafbbea24728c53ff895206e9428f3168a48d8aacc",
}
COVERAGE = {"nominal":(0,), "nominal_lower":(0,-10), "nominal_both":(0,-10,10)}
CAPS = dict(mass_kg=1.2,requested_nm=3.7,stress_pa=92000.,tracking_m=.001)


def sources(root):
    data={}
    for name,pin in PINS.items():
        raw=(root/name).read_bytes()
        if sha256(raw).hexdigest()!=pin:
            raise ValueError(f"Changed archive {name}")
        data[name]=json.loads(raw)
    return data


def record(doc,task,identity,ticks,protocol):
    trace=task["run"]["trace"]
    if (task["assessment"]["goal_m"]!=protocol["goal_m"] or task["action"]["branch"]!="icosahedral_linear"
            or task["run"]["ticks"]!=ticks or len(trace)!=ticks+1 or task["run"]["trace_sha256"]!=digest(trace)
            or task["assessment"]["trace_sha256"]!=digest(trace) or any(trace[0][k]!=v for k,v in doc["release"].items())):
        raise ValueError("Unmatched task execution")
    phases=[doc["phases"][name] for name in ("movement","hold")]
    if [phase["run"]["ticks"] for phase in phases]!=[64,16]:
        raise ValueError("Unmatched commissioning clock")
    for a,b in ((phases[0]["run"],phases[1]["run"]),(phases[1]["run"],task["run"])):
        if any(a["trace"][-1][k]!=b["trace"][0][k] for k in doc["release"]):
            raise ValueError("Discontinuous achieved state")
    for phase in phases:
        if digest(phase["run"]["trace"])!=phase["run"]["trace_sha256"]:
            raise ValueError("Changed commissioning trace")
    runs=[phase["run"] for phase in phases]+[task["run"]]
    return dict(identity=identity,release_sha256=digest(doc["release"]),trace_sha256=[r["trace_sha256"] for r in runs],
                original_gates=all(p["released"] is True and not p["failures"] for p in phases)
                and task["assessment"]["allowed"] is True and task["assessment"]["passed"] is True,
                mass_kg=identity["mass_kg"],requested_nm=max(r["peak_requested_nm"] for r in runs),
                stress_pa=max(r["stress_pa"] for r in runs),tracking_m=trace[-1]["error_m"],task_s=ticks/32,
                total_s=(80+ticks)/32)


def inventory(root=ROOT):
    data=sources(root)
    heavy_name,mid_name,low_name,timing_name=PINS
    heavy,mid,low,retiming=(data[name] for name in (heavy_name,mid_name,low_name,timing_name))
    p=retiming["receipt"]
    if (mid["sources"].get(heavy_name)!=PINS[heavy_name] or low["sources"].get(mid_name)!=PINS[mid_name]
            or [mid["section_mm"],low["section_mm"]]!=[[40,80,3.6],[40,80,3.59]] or low["offset_mm"]!=-.01
            or heavy["identity"]!=p["identity"] or p["section_mm"]!=[40,80,3.66] or heavy["target_m"]!=p["goal_m"]
            or heavy["rates_hz"]!=[32,256] or p["payload_kg"]!=heavy["payload_kg"] or p["payload_kg"]!=.15):
        raise ValueError("Unmatched nominal or sampled-wall lineage")
    for d in (mid,low):
        protocol=d["task_protocol"]
        if (d["retained_choice"]!=heavy["identity"] or d["task_ticks"]!=64 or
            any(protocol[k]!=p[k] for k in ("goal_m","caps","limits","payload_kg","model_sha256"))):
            raise ValueError("Incompatible task/choice provenance")
    return {"3.66":{"0":record(heavy,heavy["task"],heavy["identity"],48,p)},
            "3.60":{"0":record(mid,mid["result"],mid["identity"],64,p),"-10":record(low,low["result"],low["identity"],64,p)}}


def choose(records,deadline_s,coverage,caps):
    if (coverage not in COVERAGE or set(caps)!=set(CAPS) or any(type(v) not in (float,int) or not math.isfinite(v) or v<=0
            for v in [deadline_s,*caps.values()])):
        raise ValueError("Invalid coverage or caps")
    candidates={}
    for name in ("3.60","3.66"):
        witnesses=[]
        for offset in COVERAGE[coverage]:
            run=records.get(name,{}).get(str(offset))
            if run is None:
                witnesses.append(dict(offset_um=offset,status="unknown_missing_sample",trace_sha256=None,margins=None))
                continue
            values={k:run.get(k) for k in caps}
            values["task_s"]=run.get("task_s")
            limits=dict(caps,task_s=deadline_s)
            margins={k:limits[k]-v if isinstance(v,(int,float)) and math.isfinite(v) else None for k,v in values.items()}
            if run["original_gates"] is False or any(v is not None and v<0 for v in margins.values()):
                status="ineligible"
            elif run["original_gates"] is not True or not run["trace_sha256"] or any(v is None for v in margins.values()):
                status="unknown_incomplete"
            else:
                status="feasible"
            witnesses.append(dict(offset_um=offset,status=status,trace_sha256=run["trace_sha256"],margins=margins))
        statuses=[r["status"] for r in witnesses]
        status="ineligible" if "ineligible" in statuses else "feasible" if all(s=="feasible" for s in statuses) else "unknown"
        candidates[name]=dict(status=status,samples=witnesses)
    feasible=sorted((s for s,c in candidates.items() if c["status"]=="feasible"),
                    key=lambda s:(records[s]["0"]["mass_kg"],records[s]["0"]["task_s"],s))
    return dict(task_deadline_s=deadline_s,coverage=coverage,required_offsets_um=COVERAGE[coverage],caps=caps,
                candidates=candidates,feasible=feasible,selected=next(iter(feasible),None))


def audit(deadline_s=2.,coverage="nominal_lower",caps=None):
    records=inventory()
    decision=choose(records,deadline_s,coverage,CAPS if caps is None else caps)
    return dict(schema="daedalus.indicator_tolerance_choice.v1",sources=PINS,policy_sha256="4f42318fe8e91f419ddd6cb7eab716315ae3fb977975d694e02a5d0f16539aa5",
                payload_kg=.15,task_goal_m=[.448,.174,.091],records=records,decision=decision,decision_sha256=digest(decision),
                objective="minimum nominal mass, then recorded task duration, then design ID",scope="Reused synthetic indicator task. "
                "Deadline covers the indicator motion; total_s includes commissioning. Missing samples are unknown. "
                "Lower and upper are individual samples at minus and plus 10 micrometres, not a tolerance interval.")


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--deadline-s",type=float,required=True)
    parser.add_argument("--coverage",choices=COVERAGE,required=True)
    for k,v in CAPS.items():
        parser.add_argument("--"+k.replace("_","-"),dest=k,type=float,default=v)
    args=vars(parser.parse_args())
    deadline=args.pop("deadline_s")
    coverage=args.pop("coverage")
    print(encoded(audit(deadline,coverage,args)),end="")
