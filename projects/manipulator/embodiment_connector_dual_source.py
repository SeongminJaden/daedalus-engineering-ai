"""Seal a connector command mode at 125 g for use with either commissioned drive."""
from . import embodiment_indicator_plunger_coverage as io

DEV=("embodiment-connector-supervisor-v1.json","d53cfcd7cac345e04e8f6bfa004ed2e5952d475693d1fbe9174a851f877d708f")
TRANSFER=("embodiment-connector-loaded-commission-v1.json","e6fefc8134eeb6bcc4799e10e97531e064109a77b2a57fb4460a961a1a260fcd")
MODES=("baseline","octant","supervisor")
DRIVES=("cubemars_ak10_9_v2_kv60","cubemars_ak80_64_kv80")
SITES=("center_mark","keyway","outer_tab")
GATES=("completed","unclipped","tracking","displacement_m","stress_pa","stock")
digest=io.choice.digest


def witness(decision,status,run,start):
    branch=decision["branch"]
    commanded=decision["command_m"] is not None
    if run is not None and not commanded:
        raise ValueError("Execution attached to abstained policy")
    if run is None:
        outcome="abstained" if not commanded and decision["status"].startswith("abstained") else "unknown"
        return dict(status=outcome,branch=branch,trace_sha256=None)
    trace=run["trace"]
    if digest(trace)!=run["trace_sha256"] or any(trace[0][k]!=v for k,v in start.items()):
        raise ValueError("Unmatched motion or release")
    passed=all(run["checks"].get(g) is True for g in GATES) and status=="passed"
    return dict(status="passed" if passed else "failed",branch=branch,trace_sha256=run["trace_sha256"])


def seal(dev,max_teacher_sites):
    if type(max_teacher_sites)!=int or not 0<=max_teacher_sites<=len(SITES):
        raise ValueError("Invalid fallback budget")
    results={}
    for mode in MODES:
        drives={}
        for part in DRIVES:
            c=dev["cases"][part]
            sites={}
            for site in SITES:
                r=c["sites"][site]["modes"][mode]
                run=c["executions"].get(r["execution_sha256"])
                if run is not None and digest(run)!=r["execution_sha256"]:
                    raise ValueError("Changed execution")
                sites[site]=witness(r["decision"],r["status"],run,c["start"])
            calls=sum(w["branch"]=="deterministic_teacher_fallback" for w in sites.values())
            drives[part]=dict(sites=sites,fallback_sites=calls,qualified=calls<=max_teacher_sites and
                              all(w["status"]=="passed" for w in sites.values()))
        results[mode]=drives
    selected=next((m for m in MODES if all(d["qualified"] for d in results[m].values())),None)
    body=dict(selection_source=DEV,max_teacher_sites_per_drive=max_teacher_sites,goals_m=dev["goals_m"],
              policy_sha256=dev["policy_sha256"],teacher_sha256=dev["teacher_sha256"],design_sha256=dev["design_sha256"],
              control_hz=dev["control_hz"],plant_hz=dev["plant_hz"],limits=dev["limits"],
              deadline_s=dev["deadline_from_release_s"],selected=selected,modes=results)
    return dict(body=body,sha256=digest(body))


def score(receipt,transfer):
    p=receipt["body"]
    if digest(p)!=receipt["sha256"] or any(p[k]!=transfer[k] for k in (
            "goals_m","design_sha256","policy_sha256","teacher_sha256","control_hz","plant_hz","limits")) or (
            transfer["payload_kg"]!=.150 or transfer["task_ticks"]/transfer["control_hz"]!=p["deadline_s"]):
        raise ValueError("Changed decision or transfer")
    mode=p["selected"]
    if mode is None:
        return dict(status="no_selected_mode",drives=None)
    drives={}
    for d in DRIVES:
        case=transfer["cases"][d]
        start=case["release"]
        if not start or digest(start)!=case["release_sha256"] or any(case["hold"]["trace"][-1][k]!=v for k,v in start.items()):
            raise ValueError("Invalid independently commissioned release")
        sites={}
        for s in SITES:
            task=case["sites"][s]["task"]
            decision=task[{"baseline":"original","octant":"octant","supervisor":"decision"}[mode]]
            run=task["run"] if decision==task["decision"] else None
            sites[s]=witness(decision,task["status"],run,start)
        fallback=sum(w["branch"]=="deterministic_teacher_fallback" for w in sites.values())
        drives[d]=dict(sites=sites,release_sha256=case["release_sha256"],fallback_sites=fallback,
                       qualified=all(w["status"]=="passed" for w in sites.values()) and fallback<=p["max_teacher_sites_per_drive"])
    return dict(status="both_passed" if all(r["qualified"] for r in drives.values()) else "not_verified",drives=drives)


def audit(root=io.choice.ROOT):
    dev=io.read(root,DEV)
    receipts=[seal(dev,n) for n in (0,1)]
    transfer=io.read(root,TRANSFER)
    return dict(schema="daedalus.connector_dual_source.v1",sources=dict([DEV,TRANSFER]),
                cases=[dict(selection=r,transfer=score(r,transfer)) for r in receipts],
                scope="Three independently reset connector sites per configured drive. Mode frozen at 125 g and scored "
                      "on archived own-release 150 g evidence. Reused synthetic fixture; no mechanical interchangeability test.")


if __name__=="__main__":
    print(io.choice.encoded(audit()),end="")
