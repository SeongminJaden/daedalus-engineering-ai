"""Continue the frozen shelf clone only from achieved, released checkpoint states."""
import json
import math

import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_shelf_clone_first_leg as first

SHA = "d484a49c8262575ce0c23e3e782072f8bb2321078842ed44d616e33dcf5eea44"
ARCHIVE = first.ARCHIVE.with_name("embodiment-shelf-clone-sequence-v1.json")
PERIODS = (54,90)
sites = first.first.timing.prior.via.direct.postures.sites
loaded = sites.short.loaded


def continuation(arm, before, command, goal, limits):
    q,v,ref = [np.array(before[k]) for k in ("q_rad","qd_rad_s","reference_q_rad")]
    ik = sites.ik.solve_position(arm,command,q,.0001,[4.]*6,70,2700.)
    result = dict(ik=ik,passes=False,final=None)
    if ik["position_status"]!="reached" or not ik["within_joint_limits"]:
        return dict(result,status="ik_failed")
    end=np.array(ik["retarget_q_rad"])
    via=ref+0.375*(end-ref)
    via[4]-=1.
    knots=[ref.tolist(),via.tolist(),end.tolist()]
    result["knots"]=knots
    if not arm.within_limits(via,tol=0.):
        return dict(result,status="via_outside_limits")
    refs=[dict(time_s=t/32,reference_q_rad=loaded.reference(knots,PERIODS,t)[0].tolist()) for t in range(145)]
    run,beam=loaded.phase(arm,q,v,knots,PERIODS,goal,refs,limits)
    trace=run["trace"]
    measure=sites.short.schedule.stock_evaluator(arm)
    stock=[measure(s) for s in trace]
    failed=[dict(tick=s["hold_tick"],pair=p) for s in stock for p in s["pairs"] if p["status"]!="positive_gap"]
    nearest=min((p["distance_mm"],s["hold_tick"],p["pair"]) for s in stock for p in s["pairs"])
    clear=not failed and all(len(s["pairs"])==10 for s in stock)
    checks=dict(**beam["checks"],completed=run["completed"],unclipped=run["clipped_commands"]==0,
                sampled_stock_clear=clear if run["completed"] or not clear else None)
    tcp=forward_kinematics(arm,trace[-1]["q_rad"]).tool_position().tolist()
    result.update(status="completed" if run["completed"] else "plant_stop",passes=all(v is True for v in checks.values()),
                  start=trace[0],final=trace[-1],trace_sha256=loaded.digest(trace),reference_sha256=loaded.digest(refs),
                  checks=checks,metrics=sites.short.parent.metrics(run,beam),effort=first.first.timing.effort(run),
                  achieved_to_command_m=math.dist(tcp,command),achieved_to_goal_m=math.dist(tcp,goal),
                  stock=dict(count=sum(len(s["pairs"]) for s in stock),minimum_mm=nearest[0],tick=nearest[1],
                             pair=nearest[2],failures=failed,digest=loaded.digest(stock)))
    return result


def advance(arm,model,goals,first_run,limits):
    rows=[]
    previous=first_run
    for index,goal in enumerate(goals[1:],1):
        row=dict(site=index,goal_m=goal,request=None,decision=None,run=None,command_to_goal_m=None)
        rows.append(row)
        if previous is None or not previous["passes"]:
            row["status"]="blocked_by_predecessor"
            continue
        before=previous["final"]
        tool=forward_kinematics(arm,before["q_rad"]).tool_position().tolist()
        req=dict(tool_xyz=tool,goal_xyz=goal,model_sha256=first.source.digest(model),
                 observed_state_sha256=loaded.digest(before))
        decision=first.source.prior.issue(model,tool,goal)
        row.update(request=req,request_sha256=loaded.digest(req),decision=decision)
        cmd=decision["command_target_xyz_m"]
        if cmd is None:
            row["status"]="abstained"
            previous=None
            continue
        previous=continuation(arm,before,cmd,goal,limits)
        row.update(run=previous,status="passed" if previous["passes"] else "failed",
                   command_to_goal_m=math.dist(cmd,goal))
    return rows


def audit():
    pin=first.source.prior.bundle.pinned
    first_leg=pin(first.ARCHIVE,SHA)
    policy=pin(first.source.ARCHIVE,first.SHA)
    entry=first.source.prior.entry
    authored=pin(entry.completion.ARCHIVE,entry.COMPLETION_SHA)
    model=policy["model"]
    arm,*_=sites.short.sources()
    keys=("design_sha256","source_task_id","source_record_id","task","split","limits","controller_hz","plant_hz","kp","kd","payload_kg")
    if (any(first_leg[k]!=authored[k] for k in keys) or loaded.digest(arm.model_dump(mode="json"))!=first_leg["design_sha256"]
            or first_leg["policy_sha256"]!=first.source.digest(model) or first_leg["decision"]!=policy["rotated"]
            or first_leg["goal_m"]!=authored["goals_m"][0] or authored["absolute_deadlines_s"]!=[3.,7.5,12.]
            or first_leg["periods"]!=[36,60] or first_leg["request"]!=policy["request"]):
        raise ValueError("Incompatible shelf control, model, task, or plant")
    t=first_leg["trial"]
    summary={k:t[k] for k in ("status","passes","final","checks","metrics","trace_sha256","achieved_to_command_m","achieved_to_goal_m","stock","effort")}
    rows=[dict(site=0,goal_m=first_leg["goal_m"],request=first_leg["request"],decision=first_leg["decision"],
               command_to_goal_m=first_leg["command_to_goal_m"],status="passed" if t["passes"] else "failed",run=summary)]
    rows+=advance(arm,model,authored["goals_m"],t,first_leg["limits"])
    return dict(schema="daedalus.shelf_clone_sequence.v1",sources={first.ARCHIVE.name:SHA,first.source.ARCHIVE.name:first.SHA,
                entry.completion.ARCHIVE.name:entry.COMPLETION_SHA},**{k:first_leg[k] for k in keys},
                policy_sha256=first_leg["policy_sha256"],absolute_deadlines_s=authored["absolute_deadlines_s"],
                authored_errors_m=authored["prior_checkpoint_errors_m"]+[authored["metrics"]["error_m"]],
                rows=rows,sequence_pass=all(r["status"]=="passed" for r in rows))


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,indent=2,allow_nan=False))
