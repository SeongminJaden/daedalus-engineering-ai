"""Simulator-free, source-authenticated selection among registered label-roll schedules."""
import argparse
import json
import math
from . import embodiment_stratified_episode_export as fmt

ROOT_REF=("embodiment-frame-label-roll-loaded-commission-v1.json","a29300c3a6f29799a3dde44d221f52e8683363bdb18df167bd720ffff5c457d5")
CLOCKS=(48,64)
GATES={"completed","unclipped","stock","stress_pa","displacement_m","tracking","mass","torque_budget","stress_budget"}


def evidence(root=fmt.ROOT):
    sources={}
    def read(ref):
        name,sha=ref
        if name in sources and sources[name]!=sha:
            raise ValueError("Conflicting source hashes")
        sources[name]=sha
        return fmt.read(root,name,sha)
    def linked(doc,field,slug):
        name="embodiment-"+slug+"-v1.json"
        return read((name,doc[field]["sources"][name]))
    independent=read(ROOT_REF)
    conditional=linked(independent,"plan","frame-label-roll-loaded-retime")
    loadstep=linked(conditional,"registration","frame-label-roll-payload")
    light=linked(loadstep,"plan","frame-label-roll-retime")
    light_comm=linked(light,"registration","light-guide-intermediate")
    heavy_comm=linked(independent,"plan","indicator-loaded-comparator")
    identity=independent["plan"]
    rows=[]
    for doc,label,field,payload_g,ticks,checks in (
        (light,"frame-label-roll-retime","registration",125,48,light["candidate"]["checks"]),
        (loadstep,"frame-label-roll-payload","plan",150,48,loadstep["checks"]),
        (conditional,"frame-label-roll-loaded-retime","registration",150,64,conditional["candidate"]["checks"]),
        (independent,"frame-label-roll-loaded-commission","plan",150,64,independent["checks"])):
        own=doc is independent
        commissioning_g=150 if own else 125
        p=doc[field]
        if (fmt.digest(p)!=doc[field+"_sha256"] or any(p[k]!=identity[k] for k in
                ("design","model","goal_m","rates_hz","caps","limits")) or
                p.get("payload_kg",p.get("known_tcp_payload_kg"))!=payload_g/1000 or
                p.get("commissioned_payload_kg",commissioning_g/1000)!=commissioning_g/1000):
            raise ValueError("Different design, protocol or payload")
        phases=({k:v["run"] for k,v in heavy_comm["phases"].items()} if own else light_comm["commissioning"])
        release=heavy_comm["release"] if own else light_comm["release"]
        movement,hold=(phases[k] for k in ("movement","hold"))
        run=doc["run"]
        trace=run["trace"]
        if (fmt.digest(release)!=p.get("start_sha256",p.get("release_sha256")) or run["ticks"]!=ticks or
                set(checks)!=GATES or any(type(v) is not bool for v in checks.values()) or
                any(fmt.digest(w["trace"])!=w["trace_sha256"] for w in (movement,hold,run)) or
                any(movement["trace"][-1][k]!=hold["trace"][0][k] or hold["trace"][-1][k]!=v or trace[0][k]!=v
                    for k,v in release.items())):
            raise ValueError("Unverified commissioning or task trace")
        phase_metrics={name:dict(torque_nm=r["peak_requested_nm"],stress_pa=r["stress_pa"],trace=r["trace_sha256"])
                       for name,r in (("commissioning_move",movement),("commissioning_hold",hold),("task",run))}
        rows.append(dict(payload_g=payload_g,commissioned_g=commissioning_g,ticks=ticks,checks=checks,
                         phase_metrics=phase_metrics,source=sources["embodiment-"+label+"-v1.json"],
                         release_sha256=fmt.digest(release),error_m=trace[-1]["error_m"]))
    if len({r["phase_metrics"]["task"]["trace"] for r in rows})!=4:
        raise ValueError("Duplicate task execution")
    return dict(sources=sources,design=identity["design"],model=identity["model"],goal_m=identity["goal_m"],
                clock_hz=32,roster_ticks=CLOCKS,options=rows,roster_sha256=fmt.digest(rows))


def decide(payload_g,deadline_s,torque_nm,stress_pa,require_independent=True,*,root=fmt.ROOT):
    if type(require_independent) is not bool or any(type(v) not in (int,float) or not math.isfinite(v) or v<=0
            for v in (payload_g,deadline_s,torque_nm,stress_pa)):
        raise ValueError("Positive finite budgets and explicit Boolean commissioning requirement needed")
    e=evidence(root)
    results=[]
    for ticks in CLOCKS:
        matched=[r for r in e["options"] if (r["payload_g"],r["ticks"])==(payload_g,ticks)]
        def missing():
            margin=deadline_s-ticks/e["clock_hz"]
            return dict(ticks=ticks,source=None,commissioned_g=None,task_trace=None,status="unknown" if margin>=0 else "ineligible",
                        reasons=["no_matching_observation"]+([] if margin>=0 else ["deadline"]),deadline_margin_s=margin,
                        torque_margin_nm=None,stress_margin_pa=None)
        if not matched or (require_independent and not any(r["commissioned_g"]==payload_g for r in matched)):
            results.append(missing())
        for row in matched:
            reasons=[k for k,v in row["checks"].items() if not v]
            phases=row["phase_metrics"]
            t=max(phases,key=lambda k:phases[k]["torque_nm"])
            s=max(phases,key=lambda k:phases[k]["stress_pa"])
            dt=deadline_s-ticks/e["clock_hz"]
            dq=torque_nm-phases[t]["torque_nm"]
            ds=stress_pa-phases[s]["stress_pa"]
            reasons.extend(k for k,v in (("deadline",dt),("caller_torque",dq),("caller_stress",ds)) if v<0)
            status="ineligible" if reasons else "eligible"
            if require_independent and row["commissioned_g"]!=payload_g:
                status="conditional_only"
                reasons.append("independent_commissioning_required")
            results.append(dict(ticks=ticks,commissioned_g=row["commissioned_g"],source=row["source"],
                                task_trace=phases["task"]["trace"],status=status,reasons=reasons,deadline_margin_s=dt,
                                torque_margin_nm=dq,stress_margin_pa=ds,torque_phase=t,stress_phase=s))
    eligible=[r for r in results if r["status"]=="eligible"]
    best=min(eligible,key=lambda r:(r["ticks"],r["commissioned_g"]!=payload_g,r["source"])) if eligible else None
    return dict(query=dict(payload_g=payload_g,deadline_s=deadline_s,torque_nm=torque_nm,stress_pa=stress_pa,
                           require_independent=require_independent),roster_sha256=e["roster_sha256"],results=results,
                selected=best,disposition="selected" if best else "insufficient_evidence" if any(
                    r["status"]=="unknown" for r in results) else "no_eligible_observed_option")


def report():
    scenarios=[(125,1.5,3.70,92000,True),(150,1.5,3.70,92000,True),(150,2.,3.70,92000,True),
               (150,2.,3.62,92000,True),(150,2.,3.70,90080,False),(175,2.,3.70,92000,True)]
    return dict(schema="daedalus.label_roll_evidence_choice.v1",evidence=evidence(),decisions=[decide(*s) for s in scenarios],
                scope="Fastest eligible observed task, independently loaded release preferred on ties. Deadline covers "
                      "task movement only. Caller torque and stress caps cover commissioning and task; source gates remain mandatory. "
                      "Missing cells are unassessed. Synthetic reused fixture, no interpolation or hardware qualification.")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--query",nargs=4,type=float,metavar=("PAYLOAD_G","DEADLINE_S","TORQUE_NM","STRESS_PA"))
    parser.add_argument("--allow-conditional",action="store_true")
    args=parser.parse_args()
    print(json.dumps(decide(*args.query,require_independent=not args.allow_conditional) if args.query else report(),
                     sort_keys=True,indent=2,allow_nan=False))
