"""Accept a nominal design only when every required sampled embodiment and task qualifies."""
import json
import math
from . import embodiment_stratified_episode_export as fmt

SAMPLES = ("embodiment-ak70-length-tolerance-v1.json","41ec20de861565f4854e7321f53b0680753769c45062c5afe9783e649a42a6e9")
NOMINAL = ("embodiment-ak70-short-link-120g-v1.json","4bba30df3adb29e95d0ef83b680d1647edbf35cfcf8ab63ef6ec26282e55e877")
OFFSETS_MM = (-1,0,1)
TASKS = ("encoder","drain")
PHASES = ("movement","hold",*TASKS)
CAPS = dict(mass_kg=1.2,torque_nm=3.7,stress_pa=92000.,task_error_m=.001)
TASK_GATES = {"completed","unclipped","stock","stress_pa","displacement_m","tracking","mass","torque_budget","stress_budget"}


def witness(run, state, checks, mass, task):
    trace = run["trace"]
    if (fmt.digest(trace)!=run["trace_sha256"] or any(trace[0][k]!=v for k,v in state.items())
            or not checks or any(type(x) is not bool for x in checks.values())):
        raise ValueError("Changed trace, release or gates")
    metrics = dict(mass_kg=mass,torque_nm=run["peak_requested_nm"],stress_pa=run["stress_pa"])
    if task:
        metrics["task_error_m"]=trace[-1]["error_m"]
    if not all(math.isfinite(x) and x>=0 for x in metrics.values()):
        raise ValueError("Invalid recorded metric")
    return dict(status="passed" if all(checks.values()) else "failed",metrics=metrics,
                trace_sha256=run["trace_sha256"],failures=[k for k,v in checks.items() if not v])


def observations(doc, p, mass):
    state = p["reset"]
    rows={}
    for name in ("movement","hold"):
        phase = doc["commissioning"].get(name)
        if phase is None:
            break
        r=phase["run"]
        gates=("completed","unclipped","stock","stress_pa","displacement_m")
        if name=="hold":
            gates+=("terminal_joint","terminal_speed","tracking")
        flags={k:r["checks"][k] for k in gates}
        flags.update(mass=mass<=CAPS["mass_kg"],torque_budget=r["peak_requested_nm"]<=CAPS["torque_nm"],
                     stress_budget=r["stress_pa"]<=CAPS["stress_pa"])
        rows[name]=witness(r,state,flags,mass,False)
        if bool(phase["failures"]) != (rows[name]["status"]=="failed"):
            raise ValueError("Inconsistent commissioning failure")
        if phase["failures"]:
            state=None
            break
        state={k:r["trace"][-1][k] for k in state}
    if doc["release"] is not None and (rows.get("hold",{}).get("status")!="passed" or state!=doc["release"]):
        raise ValueError("Incorrect qualified release")
    for task,row in doc["tasks"].items():
        if row["run"] is None:
            rows[task]=dict(status=row["status"],metrics=None,trace_sha256=None,failures=[])
            continue
        if (doc["release"] is None or row["release_sha256"]!=fmt.digest(doc["release"])
                or not row["admission"]["admitted"] or not row["start_static"]["eligible"] or not row["target_static"]["eligible"]
                or set(row["checks"])!=TASK_GATES or row["run"]["ticks"]!=64):
            raise ValueError("Invalid task evidence")
        rows[task]=witness(row["run"],doc["release"],row["checks"],mass,True)
        if rows[task]["status"]!=row["status"]:
            raise ValueError("Conflicting task outcome")
    return rows


def read_evidence(root=fmt.ROOT):
    nom,samples=[fmt.read(root,*ref) for ref in (NOMINAL,SAMPLES)]
    p=nom["plan"]
    design=p["design"]["arm_sha256"]
    reg=samples["plan"]
    if (fmt.digest(p)!=nom["plan_sha256"] or fmt.digest(reg)!=samples["plan_sha256"]
            or reg["nominal_source"]!=dict([NOMINAL]) or reg["nominal_plan_sha256"]!=nom["plan_sha256"]
            or reg["offsets_m"]!=[-.001,.001] or p["payload_kg"]!=.120 or p["ticks"]!=[64,16,64]
            or p["caps"]!={"mass_kg":CAPS["mass_kg"],"requested_torque_nm":CAPS["torque_nm"],"stress_pa":CAPS["stress_pa"]}
            or p["limits"]["goal_limit_m"]!=CAPS["task_error_m"] or samples["nominal_properties"]["design_sha256"]!=design):
        raise ValueError("Inconsistent sampled design protocol")
    data={0:observations(nom,p,p["design"]["mass_kg"])}
    ids={0:design}
    for s in samples["samples"]:
        offset=s["offset_m"]*1000
        if offset not in (-1,1) or offset in data or s["parent_design_sha256"]!=design:
            raise ValueError("Unregistered or duplicate sample")
        offset=int(offset)
        ids[offset]=s["properties"]["design_sha256"]
        if len(set(ids.values()))!=len(ids):
            raise ValueError("Reused geometry identity")
        data[offset]=observations(s,p,s["mass_kg"])
    return data,ids,p


def decide(data, design, caps):
    if set(caps)!=set(CAPS) or any(type(v) not in (int,float) or not 0<v<=CAPS[k] for k,v in caps.items()):
        raise ValueError("Caps must be positive, explicit and within registered limits")
    failed,unknown,worst=[],[],{}
    for offset in OFFSETS_MM:
        for phase in PHASES:
            location=dict(offset_mm=offset,phase=phase)
            row=data.get(offset,{}).get(phase)
            if not row or row["status"] not in ("passed","failed","withheld_static","ik_failed"):
                unknown.append(dict(**location,status=row["status"] if row else "unobserved"))
                continue
            if row["status"]!="passed":
                failed.append(dict(**location,reason=row["status"],gates=row["failures"]))
            if row["metrics"] is None:
                if row["status"]=="passed":
                    unknown.append(dict(**location,status="missing_metrics"))
                continue
            required=set(caps) if phase in TASKS else set(caps)-{"task_error_m"}
            if not row.get("trace_sha256") or set(row["metrics"])!=required or any(
                    not math.isfinite(v) or v<0 for v in row["metrics"].values()):
                unknown.append(dict(**location,status="incomplete_measurement"))
                continue
            for metric,value in sorted(row["metrics"].items()):
                margin=caps[metric]-value
                if metric not in worst or margin<worst[metric]["margin"]:
                    worst[metric]=dict(**location,value=value,margin=margin,trace_sha256=row["trace_sha256"])
                if margin<0:
                    failed.append(dict(**location,reason=metric,margin=margin))
    status="ineligible" if failed else "unknown" if unknown else "eligible"
    return dict(caps=caps,status=status,selected_design=design if status=="eligible" else None,
                failed=failed,unknown=unknown,worst=worst)


def report():
    data,ids,p=read_evidence()
    contexts={"registered":CAPS,"torque_reserve":dict(CAPS,torque_nm=3.67),
              "mass_budget":dict(CAPS,mass_kg=.814),"stress_budget":dict(CAPS,stress_pa=85800.)}
    return dict(schema="daedalus.ak70_tolerance_decision.v1",sources=dict((NOMINAL,SAMPLES)),policy_sha256=p["policy_sha256"],
                payload_kg=p["payload_kg"],goals_m=p["goals_m"],offsets_mm=OFFSETS_MM,phases=PHASES,design_ids=ids,
                observations=data,decisions={k:decide(data,ids[0],c) for k,c in contexts.items()},
                scope="Decision on the registered nominal design under all three independently commissioned length samples. "
                "Each task restarts from its own sample release. Retrospective synthetic evidence, no intervening lengths or hardware assessed.")


if __name__=="__main__":
    print(json.dumps(report(),sort_keys=True,indent=2,allow_nan=False))
