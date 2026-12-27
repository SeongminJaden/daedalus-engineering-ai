"""Select morphology on the original indicator reset, then score a distinct fixture/reset."""
import math
from . import embodiment_indicator_plunger_coverage as io
from . import embodiment_station_design_cover as stations

digest=io.choice.digest
BASE=dict(mass_kg=1.2,requested_nm=3.70,stress_pa=92000.,tracking_m=.001,task_s=2.)
MODEL="4f42318fe8e91f419ddd6cb7eab716315ae3fb977975d694e02a5d0f16539aa5"


def verdict(row,caps):
    if set(caps)!=set(BASE) or any(type(v) not in (int,float) or not math.isfinite(v) or v<=0 for v in caps.values()):
        raise ValueError("Invalid constraint context")
    margins={k:v-row["metrics"][k] if type(row["metrics"].get(k)) in (int,float)
             and math.isfinite(row["metrics"][k]) else None for k,v in caps.items()}
    if row["action"]=="abstained":
        status="policy_abstained"
    elif row["passed"] is False or any(x is not None and x<0 for x in margins.values()):
        status="ineligible"
    elif row["action"]!="issued" or row["passed"] is not True or not row["task_trace"] or None in margins.values():
        status="unknown"
    else:
        status="eligible"
    return dict(status=status,margins=margins)


def development(root):
    data=io.read(root,io.DATA)
    io.dataset.validate(data,root)
    raw=io.choice.sources(root)
    task=data["task"]
    rows={}
    for r in data["rows"]:
        x,y=r["design_input"],r["outcome"]
        if x["wall_offset_um"]!=0:
            continue
        doc=raw[r["execution_source"]["archive"]]
        action=doc.get("result",doc.get("task"))
        m=action["assessment"]["metrics"]
        if task["policy_sha256"]!=MODEL or action["assessment"]["goal_m"]!=task["goal_m"]:
            raise ValueError("Unmatched indicator task")
        rows[x["nominal_wall_mm"]]=dict(identity=y["actual_identity"],release=y["release_sha256"],
                commission=y["trace_sha256"][:2],task_trace=y["trace_sha256"][-1],action=y["adapted_request"],
                passed=y["original_gates"],ticks=x["task_ticks"],metrics=dict(mass_kg=y["actual_identity"]["mass_kg"],
                requested_nm=m["requested_nm"],stress_pa=m["stress_pa"],tracking_m=m["tracking_m"],task_s=x["task_ticks"]/32))
    return dict(source=io.DATA,role="retrospective_selection_only",task=task,rows=rows)


def seal(dev,caps):
    assessments={d:verdict(r,caps) for d,r in dev["rows"].items()}
    eligible=[d for d,v in assessments.items() if v["status"]=="eligible"]
    selected=min(eligible,key=lambda d:(dev["rows"][d]["metrics"]["mass_kg"],d)) if eligible else None
    body=dict(development_sha256=digest(dev),caps=caps,assessments=assessments,selected=selected)
    return dict(body=body,sha256=digest(body))


def evaluate(dev,receipt,new,relay):
    p=receipt["body"]
    if digest(p)!=receipt["sha256"] or digest(dev)!=p["development_sha256"] or receipt!=seal(dev,p["caps"]):
        raise ValueError("Unsealed choice")
    protocol=new["protocol"]
    r=relay["registration"]["body"]
    if (digest(protocol)!=new["protocol_sha256"] or digest(r)!=relay["registration"]["sha256"] or
            r["model_sha256"]!=dev["task"]["policy_sha256"] or r["model_sha256"]!=protocol["model_sha256"] or
            protocol["load_kg"]!=r["payload_kg"] or r["payload_kg"]!=dev["task"]["payload_kg"] or
            protocol["rates_hz"]!=r["rates_hz"] or r["rates_hz"]!=dev["task"]["rates_hz"] or
            r["selected_goal_m"]==dev["task"]["goal_m"] or digest(protocol["reset"])==dev["task"]["initial_state_sha256"]):
        raise ValueError("Different model/load or invalid task/reset split")
    train_hashes={h for d in dev["rows"].values() for h in [d["release"],*d["commission"],d["task_trace"]]}
    scored={}
    for branch,row in zip(new["rows"],relay["rows"],strict=True):
        name=f'{branch["wall_mm"]:.2f}'
        d=dev["rows"][name]
        y=row["assessment"]
        if (row["start"]!=dict(identity=d["identity"],release_sha256=digest(branch["release"])) or
                branch["identity"]!=d["identity"] or y["goal_m"]!=r["selected_goal_m"]):
            raise ValueError("Unmatched evaluation identity")
        commission=[]
        for phase in ("movement","hold"):
            v=branch["phases"][phase]
            if v["failures"] or digest(v["run"]["trace"])!=v["run"]["trace_sha256"]:
                raise ValueError("Changed commissioning evidence")
            commission.append(v["run"]["trace_sha256"])
        h=y["trace_sha256"]
        if h and (row["run"] is None or digest(row["run"]["trace"])!=h or
                  any(row["run"]["trace"][0][k]!=v for k,v in branch["release"].items())):
            raise ValueError("Invalid evaluation trace")
        if train_hashes.intersection([h,*commission,branch["release_sha256"]]):
            raise ValueError("Shared release or execution across split")
        m=y["metrics"] or {}
        evidence=dict(action=(row["action"] or {}).get("status"),passed=y["passed"],task_trace=h,
                      metrics=dict(mass_kg=d["identity"]["mass_kg"],requested_nm=m.get("requested_nm"),
                      stress_pa=m.get("stress_pa"),tracking_m=m.get("tracking_m"),task_s=r["ticks"]/32 if h else None))
        scored[name]=dict(**verdict(evidence,p["caps"]),evidence=evidence,commission=commission,
                          release_sha256=branch["release_sha256"],development_ticks=d["ticks"],evaluation_ticks=r["ticks"])
    selected=p["selected"]
    return dict(scored=scored,frozen_selection=selected,frozen_status=scored[selected]["status"] if selected else "abstained",
                full_batch_duty=None)


def audit(root=io.choice.ROOT):
    dev=development(root)
    contexts=dict(registered=BASE,stress_torque_reserve=dict(BASE,stress_pa=91700.,requested_nm=3.59),
                  incompatible_reserves=dict(BASE,stress_pa=91700.,requested_nm=3.57))
    receipts={k:seal(dev,c) for k,c in contexts.items()}
    new,relay=[io.read(root,r) for r in (stations.RESET,stations.RELAY)]
    return dict(schema="daedalus.task_reset_transfer.v1",development=dev,receipts=receipts,
                evaluation_sources=dict((stations.RESET,stations.RELAY)),
                evaluations={k:evaluate(dev,r,new,relay) for k,r in receipts.items()},
                scope="Retrospective morphology selection at a two-second deadline. Development indicator executions "
                "use 64/48 ticks; evaluation relay uses 64 for both. The heavier arm changes schedule. One paired reset "
                "per side; task and reset effects are confounded. No training or four-visit extrapolation.")


if __name__=="__main__":
    print(io.choice.encoded(audit()),end="")
