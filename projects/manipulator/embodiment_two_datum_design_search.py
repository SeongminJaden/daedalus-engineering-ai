"""Select a commissioned wall design under a specified frozen policy on two observed tasks."""
import math
from . import embodiment_indicator_plunger_coverage as io

digest=io.choice.digest
SOURCES={
    "ejector":("embodiment-ejector-plate-transfer-v1.json","c4efc9f800fc46dbdf3f82681fe793a6edee95ea58de90dc86930b299f323f76"),
    "lattice":("embodiment-lattice-datum-execution-v1.json","5c1331c25f7676509920c20d939567c396b50f4bc3185349330e19c7fd9ff051")}
RELEASES={
    "3.59":("embodiment-lower-wall-yaw-indicator-v1.json","fa0762415897adcfbc95c71ffb53d7b63281d679ab810061efb916129c996c56"),
    "3.61":("embodiment-upper-wall-yaw-indicator-v1.json","10aa6444304cff0d966ee96623001dbce2c85798223dfc33bfacf20932ad58f9")}
CAPS=dict(mass_kg=1.2,requested_nm=3.70,stress_pa=92000.,tracking_m=.001,deadline_s=2.)
SCENARIOS=dict(registered=CAPS,stress_reserve=dict(CAPS,stress_pa=90800.),
               torque_reserve=dict(CAPS,requested_nm=3.562),joint_reserves=dict(CAPS,requested_nm=3.562,stress_pa=90800.))


def inventory(root=io.choice.ROOT):
    releases={w:io.read(root,ref) for w,ref in RELEASES.items()}
    records={w:dict(identity=d["identity"],release_sha256=digest(d["release"]),policies={}) for w,d in releases.items()}
    policy_ids={}
    owners={}
    for task,ref in SOURCES.items():
        doc=io.read(root,ref)
        p=doc["registration"]["body"]
        ids=dict(frozen=p["model_sha256"],combined=p["combined_model_sha256"])
        if (digest(p)!=doc["registration"]["sha256"] or (policy_ids and ids!=policy_ids)
                or (p["ticks"],p["payload_kg"],p["rates_hz"])!=(64,.15,[32,256])):
            raise ValueError("Unmatched registration")
        policy_ids=ids
        for wall,design in records.items():
            start=dict(identity=design["identity"],release_sha256=design["release_sha256"])
            matches=[r for r in doc["rows"] if r["start"]==start]
            if not matches:
                continue
            if len(matches)!=1 or start not in p["starts"]:
                raise ValueError("Ambiguous release")
            row,=matches
            for label,model in policy_ids.items():
                cells=design["policies"].setdefault(model,{})
                decision=row["policies"].get(label)
                if not decision:
                    continue
                action=decision["action"] or {}
                key=decision["execution"]
                cell=dict(status=decision["status"],branch=action.get("branch"),trace=None,measured=None,passed=None)
                cells[task]=cell
                if not key or key not in row["executions"]:
                    if decision["physical_passed"] is not None:
                        raise ValueError("Physical verdict without evidence")
                    continue
                witness=row["executions"][key]
                if witness["start"]!=start or witness["action"]["command_m"]!=action["command_m"]:
                    raise ValueError("Different start or command")
                run=witness["run"]
                if run is None:
                    if decision["physical_passed"] is not None:
                        raise ValueError("Verdict without trajectory")
                    continue
                h=run["trace_sha256"]
                state=releases[wall]["release"]
                if (digest(run["trace"])!=h or h!=witness["assessment"]["trace_sha256"]
                        or run["ticks"]!=p["ticks"] or any(run["trace"][0][k]!=v for k,v in state.items())
                        or witness["assessment"]["goal_m"]!=p["selected_goal_m"]
                        or witness["assessment"]["passed"]!=decision["physical_passed"]
                        or owners.setdefault(h,(task,wall,key))!=(task,wall,key)):
                    raise ValueError("Invalid or duplicated physical witness")
                cell.update(trace=h,passed=decision["physical_passed"],measured=dict(
                    mass_kg=start["identity"]["mass_kg"],requested_nm=run["peak_requested_nm"],stress_pa=run["stress_pa"],
                    tracking_m=run["trace"][-1]["error_m"],deadline_s=run["ticks"]/p["rates_hz"][0]))
    return dict(models=policy_ids,designs=records,unique_plant_runs=len(owners))


def choose(data,model,caps,required_tasks=("ejector","lattice")):
    if (not isinstance(model,str) or set(caps)!=set(CAPS) or not required_tasks or
            len(set(required_tasks))!=len(required_tasks) or
            any(type(v) not in (int,float) or not math.isfinite(v) or v<=0 for v in caps.values())):
        raise ValueError("Invalid design constraints")
    rows={}
    for wall,design in data["designs"].items():
        cells=design["policies"].get(model,{})
        tasks={}
        for task in required_tasks:
            cell=cells.get(task) or {}
            m=cell.get("measured") or {}
            margins={k:limit-m[k] if type(m.get(k)) in (int,float) and math.isfinite(m[k]) else None for k,limit in caps.items()}
            if cell.get("passed") is False or any(v is not None and v<0 for v in margins.values()):
                status="ineligible"
            elif cell.get("passed") is True and cell.get("trace") and None not in margins.values():
                status="eligible"
            else:
                status="unassessed"
            tasks[task]=dict(status=status,source_status=cell.get("status"),margins=margins,trace=cell.get("trace"))
        statuses={x["status"] for x in tasks.values()}
        status="ineligible" if "ineligible" in statuses else "eligible" if statuses=={"eligible"} else "unassessed"
        rows[wall]=dict(status=status,tasks=tasks)
    feasible=sorted((w for w,r in rows.items() if r["status"]=="eligible"),key=lambda w:(data["designs"][w]["identity"]["mass_kg"],w))
    return dict(model_sha256=model,caps=caps,required_tasks=list(required_tasks),designs=rows,feasible=feasible,
                selected=next(iter(feasible),None))


def audit():
    data=inventory()
    choices={k:{label:choose(data,m,caps) for label,m in data["models"].items()} for k,caps in SCENARIOS.items()}
    return dict(schema="daedalus.two_datum_design_search.v1",sources=dict((*SOURCES.values(),*RELEASES.values())),evidence=data,
                scenarios=choices,scope="Minimum observed assembly mass with inclusive task-motion constraints across both reused "
                "synthetic datums at 150 g. Shared release per design; matching policy commands share one plant trace. "
                "The learned fallback has no independent closed-loop witness on these tasks.")


if __name__=="__main__":
    print(io.choice.encoded(audit()),end="")
