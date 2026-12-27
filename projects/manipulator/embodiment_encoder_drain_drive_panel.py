"""Paired, retrospective two-task drive panel using authenticated simulation records."""
import json
import math

from . import embodiment_stratified_episode_export as fmt

PINS = {
    "ak80":("embodiment-encoder-deep-commission-v1.json","cfa7e47cd9790847dddd5010cbf3dd8bd8d13412332f9f9ec9ee3165c887c004"),
    "ak70":("embodiment-encoder-ak70-v1.json","18e92fffb562c7886b03183a5bdb3c673a3d3740b25db5454fb4dc008fcc598d"),
    "drain":("embodiment-ak70-drain-transfer-v1.json","f20353e2ccdef7f36cf810168046c6a315c9a2f8c758c1bbbbef5daf2932ffbb")}
TASKS = ("encoder","drain")
GATES = {"completed","mass","displacement_m","stress_pa","stock","stress_budget","torque_budget","unclipped","tracking"}


def verify_trace(run,state):
    trace=run["trace"]
    if fmt.digest(trace)!=run["trace_sha256"] or any(trace[0][k]!=v for k,v in state.items()):
        raise ValueError("Changed trace or handoff")
    return {k:trace[-1][k] for k in state}


def export(root=fmt.ROOT):
    docs={k:fmt.read(root,*ref) for k,ref in PINS.items()}
    a,b,c=(docs[k] for k in ("ak80","ak70","drain"))
    for doc in docs.values():
        if fmt.digest(doc["plan"])!=doc["plan_sha256"]:
            raise ValueError("Changed protocol")
    p,q,dr=(doc["plan"] for doc in (a,b,c))
    if (any(p[k]!=q[k] for k in ("section_mm","goal_m","clock_ticks","policy_sha256","reset","caps","payload_kg","limits","rates_hz"))
            or p["clock_ticks"]!=[64,16,64] or q["payload_kg"]!=.100 or p["design"]["arm_sha256"]!=q["design"]["arm_sha256"]
            or p["design"]["drive"]==q["design"]["drive"] or dr["sources"].get(PINS["ak70"][0])!=PINS["ak70"][1]
            or any(dr[k]!=q[k] for k in ("payload_kg","caps","limits","rates_hz","design"))
            or dr["model"]!=q["policy_sha256"] or dr["ticks"]!=64 or c["start"]!=b["release"]
            or dr["hold_trace"]!=b["commissioning"]["hold"]["run"]["trace_sha256"]):
        raise ValueError("Unmatched design controls or task lineage")
    releases={}
    for label in ("ak80","ak70"):
        doc=docs[label]
        state=doc["plan"]["reset"]
        hashes=[]
        for phase in ("movement","hold"):
            item=doc["commissioning"][phase]
            if not item["released"] or item["failures"]:
                raise ValueError("Unqualified commissioning")
            state=verify_trace(item["run"],state)
            hashes.append(item["run"]["trace_sha256"])
        if state!=doc["release"]:
            raise ValueError("Mismatched release")
        releases[label]=dict(design=doc["plan"]["design"],release_sha256=fmt.digest(state),commissioning_traces=hashes)
    rows=[]
    traces=set()
    for drive in releases:
        for task in TASKS:
            key=drive if task=="encoder" else "drain" if drive=="ak70" else None
            row=dict(drive=drive,task=task,release_sha256=releases[drive]["release_sha256"],
                     dynamic_pass=None,metrics=None,checks=None,trace_sha256=None,source=None)
            if key:
                doc=docs[key]
                run=doc["run"]
                verify_trace(run,docs[drive]["release"])
                checks=doc["checks"]
                if (set(checks)!=GATES or any(type(v) is not bool for v in checks.values())
                        or run["trace_sha256"] in traces or run["trace"][-1]["tick"]!=64
                        or not doc["admission"]["admitted"] or not doc["target_static"]["eligible"]
                        or not doc["start_static"]["eligible"] or all(checks.values())!=(doc["status"]=="passed")):
                    raise ValueError("Invalid task evidence")
                traces.add(run["trace_sha256"])
                row.update(dynamic_pass=all(checks.values()),metrics=dict(torque_nm=run["peak_requested_nm"],
                    stress_pa=run["stress_pa"],goal_error_m=run["trace"][-1]["error_m"],min_gap_mm=run["min_gap_mm"]),
                    checks=checks,trace_sha256=run["trace_sha256"],source=PINS[key][0])
            rows.append(row)
    return dict(schema="daedalus.encoder_drain_drive_panel.v1",sources=dict(PINS.values()),
                drives=releases,rows=rows,policy_sha256=p["policy_sha256"],caps=p["caps"],limits=p["limits"],
                section_mm=p["section_mm"],goals_m=dict(encoder=q["goal_m"],drain=dr["geometry"]["goal_m"]),
                role=dict(encoder="reused_design_development",drain="previously_studied_transfer"),
                payload_kg=.100,task_ticks=64,rates_hz=p["rates_hz"])


def decide(data, tasks, torque_cap_nm):
    if (not tasks or len(tasks)!=len(set(tasks)) or set(tasks)-set(TASKS)
            or not math.isfinite(torque_cap_nm) or not 0<torque_cap_nm<=data["caps"]["requested_torque_nm"]):
        raise ValueError("Invalid mandatory task set or torque budget")
    results={}
    for drive in data["drives"]:
        failed,unknown=[],[]
        for task in tasks:
            row,=[r for r in data["rows"] if (r["drive"],r["task"])==(drive,task)]
            if row["dynamic_pass"] is None:
                unknown.append(task)
                continue
            gates=[k for k,v in row["checks"].items() if not v]
            if row["metrics"]["torque_nm"]>torque_cap_nm and "torque_budget" not in gates:
                gates.append("torque_budget")
            if gates:
                failed.append(dict(task=task,gates=sorted(gates)))
        results[drive]=dict(status="ineligible" if failed else "unknown" if unknown else "eligible",
                            failed=failed,unobserved=unknown)
    eligible=[d for d,s in results.items() if s["status"]=="eligible"]
    chosen=min(eligible,key=lambda d:(data["drives"][d]["design"]["mass_kg"],d),default=None)
    return dict(tasks=list(tasks),torque_cap_nm=torque_cap_nm,selected_observed=chosen,candidates=results)


def report():
    d=export()
    return dict(dataset=d,dataset_sha256=fmt.digest(d),decisions=[decide(d,t,c) for t,c in
                ((TASKS,3.70),(TASKS,3.69),(("drain",),3.70),(("drain",),3.30))],
                scope="Smallest forearm-plus-drive mass among observed fully passing candidates. "
                      "Two tasks start independently; AK70 shares one commissioning event across both. "
                      "Incomplete comparator coverage, reused synthetic tasks, no installed-hardware evidence.")


if __name__=="__main__":
    print(json.dumps(report(),sort_keys=True,indent=2,allow_nan=False))
