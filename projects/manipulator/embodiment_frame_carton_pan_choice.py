"""Select only source-witnessed carton-to-pan design/policy chains under local deadlines."""
import json
import math
from . import embodiment_stratified_episode_export as fmt

PAN = ("embodiment-frame-weigh-pan-v1.json","93c8a7aae455d4f1728fa66e2128b9e8c6f0e917204a59dc79beb671c5d1b800")
TASKS = ("carton","pan")
GATES = {"completed","unclipped","stock","stress_pa","displacement_m","tracking","mass","torque_budget","stress_budget"}


def phase(checks, error, torque, stress, clearance, displacement, clips, traces):
    if set(checks)!=GATES or any(type(v) is not bool for v in checks.values()):
        raise ValueError("Changed physical gates")
    return dict(checks=checks,error_m=error,peak_requested_nm=torque,stress_pa=stress,min_gap_mm=clearance,
                displacement_m=displacement,clipped_commands=clips,trace_ids=traces)


def load(root=fmt.ROOT):
    pan=fmt.read(root,*PAN)
    p=pan["registration"]
    def linked(sources,slug):
        name="embodiment-frame-"+slug+"-v1.json"
        return fmt.read(root,name,sources[name])
    settled=linked(p["sources"],"carton-settle")
    move=linked(p["sources"],"carton-retime")
    baseline=linked(settled["sources"],"carton-replay")
    carton=linked(p["sources"],"carton-rim")
    adapted=linked(p["sources"],"axis-curriculum")
    if (fmt.digest(p)!=pan["registration_sha256"] or p["caps"]!=baseline["caps"] or
            p["design"]!=baseline["design"] or p["payload_kg"]!=baseline["payload_kg"] or
            adapted["model"]["sha256"]!=baseline["model"] or adapted["model"]["body"]["parent_sha256"]!=carton["registration"]["model"]):
        raise ValueError("Changed design, policy, or task lineage")
    stages=[move["run"],settled["hold_run"],pan["run"]]
    states=[baseline["start"],settled["hold_start"],settled["qualified_end"]]
    if fmt.digest(states[-1])!=p["start_sha256"]:
        raise ValueError("Changed pan start")
    for i,(run,state) in enumerate(zip(stages,states,strict=True)):
        if (fmt.digest(run["trace"])!=run["trace_sha256"] or any(run["trace"][0][k]!=v for k,v in state.items())
                or (i and any(stages[i-1]["trace"][-1][k]!=v for k,v in state.items()))):
            raise ValueError("Discontinuous chain")
    traces=[r["trace_sha256"] for r in stages]
    if any(d["execution"]!=traces[-1] or d["command_m"]!=pan["decisions"]["adapted_radial"]["command_m"]
           for d in pan["decisions"].values()):
        raise ValueError("Expected a shared pan execution")
    c=settled["aggregate"]
    r=pan["run"]
    phases=dict(carton=phase(c["checks"],c["error_at_40_ticks_m"],c["peak_requested_nm"],c["stress_pa"],c["min_gap_mm"],
                             c["displacement_m"],c["clipped_commands"],traces[:2]),
                pan=phase(pan["checks"],r["trace"][-1]["error_m"],r["peak_requested_nm"],r["stress_pa"],r["min_gap_mm"],
                          r["displacement_m"],r["clipped_commands"],traces[2:]))
    models=dict(frozen=carton["registration"]["model"],adapted=baseline["model"])
    candidates=[]
    for design,inputs in carton["rows"].items():
        for policy,model in models.items():
            short=design=="short"
            first=baseline["decisions"][design][policy+"_radial"]["status"]
            candidates.append(dict(design=design,design_sha256=carton["registration"]["designs"][design],
                mass_kg=inputs["modeled_mass_kg"],policy=policy,model=model,
                carton_status="passed" if short and policy=="adapted" else first,
                carton=phases["carton"] if short and policy=="adapted" else None,
                pan=phases["pan"] if short else None,
                pan_start="qualified adapted carton end" if short else None))
    controls={24:baseline["checks"],32:move["candidate"]["checks"]}
    if any(all(gates.values()) or set(gates)!=GATES for gates in controls.values()):
        raise ValueError("Changed failed deadline controls")
    return dict(source=dict([PAN]),caps=p["caps"],limits=p["limits"],candidates=candidates,
                durations_s=dict(carton=sum(run["ticks"] for run in stages[:2])/32,pan=r["ticks"]/32),
                failed_short_adapted_carton_controls=controls,unique_chain_traces=traces)


def decide(evidence,deadlines):
    if set(deadlines)!=set(TASKS) or any(type(x) not in (int,float) or not math.isfinite(x) or x<=0 for x in deadlines.values()):
        raise ValueError("Two positive finite task deadlines required")
    rows=[]
    for c in evidence["candidates"]:
        rejected=[]
        missing=[]
        if c["mass_kg"]>evidence["caps"]["mass_kg"]:
            rejected.append("mass")
        if c["carton_status"] in ("abstained","static_fail"):
            rejected.append("carton_"+c["carton_status"])
        for task in TASKS:
            w=c[task]
            if w is None:
                missing.append(task+"_dynamics")
                continue
            if task=="pan" and c["carton"] is None:
                missing.append("pan_from_own_policy_prefix")
                continue
            if evidence["durations_s"][task]>deadlines[task]:
                rejected.append(task+"_deadline")
            if set(w["checks"])!=GATES or not w["trace_ids"]:
                missing.append(task+"_gate_or_trace")
            else:
                rejected.extend(task+"_"+k for k,v in w["checks"].items() if v is not True)
        rows.append(dict(design=c["design"],policy=c["policy"],mass_kg=c["mass_kg"],rejected=rejected,missing=missing,
                         status="observed_ineligible" if rejected else "unknown" if missing else "eligible"))
    eligible=[r for r in rows if r["status"]=="eligible"]
    winner=min(eligible,key=lambda r:(r["mass_kg"],r["design"],r["policy"])) if eligible else None
    return dict(deadlines_s=deadlines,assessments=rows,selected=([winner["design"],winner["policy"]] if winner else None),
                disposition="selected" if winner else "insufficient_evidence" if any(r["status"]=="unknown" for r in rows)
                else "no_eligible_observed_option")


def report():
    e=load()
    return dict(schema="daedalus.frame_carton_pan_choice.v1",evidence=e,
                decisions=[decide(e,dict(carton=t,pan=1.)) for t in (1.,1.25)],
                scope="Retrospective two-stage route and local deadlines. Pan command shared at adapted carton "
                      "terminal state only. No alternate nominal dynamics, alternate schedule inference or training.")


if __name__=="__main__":
    print(fmt.encode(report()).decode())
