"""Fixed 3 s continuation to the final registered shelf site after verified release."""
import json
import numpy as np
from . import embodiment_shelf_second_retime as second

SOURCE=second.ARCHIVE
SHA="5d3e51757b2bf7d2771e99d2fcc58fef5a3a7e18643d0083ec9b7ad4e9a043de"
ARCHIVE=SOURCE.with_name("embodiment-shelf-third-handoff-v1.json")
PERIODS=(36,60)


def ready(previous):
    return (previous["sequence_pass"] is True and previous["stop"] is None
            and all(v is True for v in previous["checks"].values()) and previous["checks"].get("completed") is True)


def audit():
    first=second.handoff.first
    sites=first.timing.prior.via.direct.postures.sites
    short=sites.short
    loaded=short.loaded
    pin=loaded.replay.DYNAMICS.paired.bundle.pinned
    prev=pin(SOURCE,SHA)
    registry=pin(first.TASK_FILE,first.TASK_SHA)
    task,=[r for r in registry["records"] if r["record_id"]==prev["source_record_id"]]
    goals=task["target_base_m"]
    if (prev["control_sha256"]!=second.SHA or prev["goals_m"]!=goals[:2] or goals[2]!=[.51,.24,-.02] or
        len(goals)!=3 or prev["source_task_id"]!=task["task_id"] or prev["split"]!=task["split"] or
        prev["absolute_deadlines_s"]!=[3.,7.5] or prev["payload_kg"]!=loaded.MASS):
        raise ValueError("Mismatched task, predecessor or load")
    report=dict(schema="daedalus.shelf_third_handoff.v1",source_sha256=SHA,task_sha256=first.TASK_SHA,
                **{k:prev[k] for k in ("design_sha256","source_record_id","source_task_id","task","split","payload_kg",
                                       "controller_hz","plant_hz","kp","kd","limits")},
                goals_m=goals,periods=PERIODS,absolute_deadlines_s=[3.,7.5,10.5],
                direct_branch=dict(status=prev["direct_branch"]["status"],third_run=None),
                prior_checkpoint_errors_m=[prev["first_metrics"]["error_m"],prev["metrics"]["error_m"]],
                original_second_control_pass=prev["control"]["passes"],sequence_pass=False,ik=None,third=None)
    if not ready(prev):
        return dict(report,status="blocked_by_predecessor")
    arm,*_=short.sources()
    if loaded.digest(arm.model_dump(mode="json"))!=prev["design_sha256"]:
        raise ValueError("Plant identity mismatch")
    terminal=prev["final"]
    q,v,ref=map(np.array,(terminal["q_rad"],terminal["qd_rad_s"],terminal["reference_q_rad"]))
    goal=goals[2]
    ik=sites.ik.solve_position(arm,goal,q,.0001,[4.]*6,70,2700.)
    report["ik"]=ik
    if ik["position_status"]!="reached" or not ik["within_joint_limits"]:
        return dict(report,status="blocked_by_third_ik")
    end=np.array(ik["retarget_q_rad"])
    via=ref+.375*(end-ref)
    via[4]-=1.
    knots=[ref.tolist(),via.tolist(),end.tolist()]
    report["knots"]=knots
    if not arm.within_limits(via,tol=0.):
        return dict(report,status="via_outside_limits")
    refs=[dict(time_s=t/32,reference_q_rad=loaded.reference(knots,PERIODS,t)[0].tolist()) for t in range(97)]
    run,beam=loaded.phase(arm,q,v,knots,PERIODS,goal,refs,prev["limits"])
    trace=run["trace"]
    measure=short.schedule.stock_evaluator(arm)
    stock=[measure(row) for row in trace]
    failures=[dict(tick=s["hold_tick"],pair=p) for s in stock for p in s["pairs"] if p["status"]!="positive_gap"]
    near=min(((p["distance_mm"],s["hold_tick"],p) for s in stock for p in s["pairs"]),key=lambda x:x[0])
    clear=not failures and all(len(t["pairs"])==10 for t in stock)
    checks=dict(**beam["checks"],completed=run["completed"],unclipped=run["clipped_commands"]==0,
                sampled_stock_clear=clear if run["completed"] or not clear else None)
    w=beam["peaks"]["stress_pa"]
    report.update(status="completed" if run["completed"] else "plant_stop",sequence_pass=all(x is True for x in checks.values()),
        third=dict(start=trace[0],final=trace[-1],stop=run["stop"],trace_sha256=loaded.digest(trace),
                   reference_sha256=loaded.digest(refs),checks=checks,metrics=short.parent.metrics(run,beam),
                   effort=first.timing.effort(run),stock=dict(count=sum(len(s["pairs"]) for s in stock),
                   digest=loaded.digest(stock),failures=failures,min_gap_mm=near[0],pair=near[2],state=trace[near[1]]),
                   stress_witness=dict(state=trace[w["tick"]],applied_nm=trace[w["tick"]-int(w["side"]=="left")]["command"]["applied_nm"])))
    return report


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,indent=2,allow_nan=False))
