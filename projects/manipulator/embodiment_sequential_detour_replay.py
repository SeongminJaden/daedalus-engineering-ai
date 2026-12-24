"""Execute the archived geometric midpoint repair on the original 625 ms leg clocks."""
import json
import math
import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_sequential_waypoint_optimizer as optimizer
from . import embodiment_sequential_tick_stock as ticks

SOURCE_SHA = "842fbccf37daa3e017d695159d3c1b3a06d93544c4d54d48354d075485f66e09"
SOURCE_PATH = optimizer.SOURCE_PATH.with_name("embodiment-sequential-waypoint-optimizer-v1.json")
TICK_SHA = optimizer.prior.prior.prior.SOURCE_SHA
TICK_PATH = optimizer.prior.prior.prior.SOURCE_PATH
DYNAMICS = ticks.parent.dynamics
SCHEDULE = DYNAMICS.paired.seq.schedule


def execute(arm,q,v,knots,periods,goal):
    trace=[]
    stop=None
    clips=0
    for tick in range(sum(periods)+1):
        elapsed=0
        for i,count in enumerate(periods):
            if tick < elapsed+count or i==len(periods)-1:
                break
            elapsed+=count
        ref,speed,acc=SCHEDULE.parent.beam.tracking.prior.state(
            np.array(knots[i]),np.array(knots[i+1]),(tick-elapsed)/count,count/32)
        error=math.dist(forward_kinematics(arm,q).tool_position(),goal)
        row=dict(time_s=tick/32,q_rad=q.tolist(),qd_rad_s=v.tolist(),reference_q_rad=ref.tolist(),
                 segment=i,command=None,task_error_m=error)
        trace.append(row)
        if tick==sum(periods):
            break
        requested=SCHEDULE.servo.requested_torque(arm,q,v,acc+36*(ref-q)+12*(speed-v))
        if not np.isfinite(requested).all():
            stop=dict(tick=tick,reason="nonfinite_command")
            break
        applied=np.clip(requested,-4.,4.)
        clipped=np.flatnonzero(requested!=applied).tolist()
        clips+=bool(clipped)
        row["command"]=dict(applied_nm=applied.tolist(),requested_nm=requested.tolist(),clipped_joints=clipped)
        for substep in range(1,9):
            q,v=SCHEDULE.servo.midpoint_step(arm,q,v,applied,1/256)
            if not np.isfinite([q,v]).all() or not arm.within_limits(q,tol=0.):
                stop=dict(tick=tick,substep=substep,reason="nonfinite_or_travel")
                break
        if stop:
            break
    return dict(trace=trace,stop=stop,completed=stop is None,goal_pass=error<=.001 if not stop else None,
                terminal_task_error_m=error if not stop else None,clipped_commands=clips,cap_nm=4.)


def audit():
    parent=ticks.parent
    pinned=DYNAMICS.paired.bundle.pinned
    opt=pinned(SOURCE_PATH,SOURCE_SHA)
    direct=pinned(parent.REPLAY_PATH,parent.REPLAY_SHA)
    control_stock=pinned(TICK_PATH,TICK_SHA)
    case,=[c for c in direct["runs"] if c["design"]=="short" and c["route"]==opt["route"]]
    arm=parent.stock._changed_forearm_length(parent.stock.build_arm(),-.02)
    arm.link("base_column").genome.section.outer_height_m=.15
    if (case["identities"]!=opt["identities"] or opt["identities"]!=control_stock["identities"]
        or parent.digest(arm.model_dump(mode="json"))!=case["identities"]["plant"]):
        raise ValueError("Design or policy mismatch")
    geometry=opt["checks"]["optimizer"]
    knots=[opt["states"][geometry["keys"][geometry["grid"].index(index)]]["q_rad"] for index in (0,3,8,16,32)]
    if knots[0]!=direct["seed_q_rad"] or knots[3:]!=[r["ik"]["q_rad"] for r in case["rows"]]:
        raise ValueError("Different start or frozen policy endpoint")
    q,v=np.array(knots[0]),np.zeros(6)
    rows=[]
    poses=[]
    kernel=parent.stock.geometry.cad.require_kernel()
    for i,(path,periods) in enumerate(((knots[:4],[4,6,10]),(knots[3:],[20]))):
        old=case["rows"][i]
        row=dict(goal_m=old["goal_m"],deadline_s=old["deadline_s"],direct_status=old["status"],
                 direct_error_m=old["run"]["terminal_task_error_m"],direct_clips=old["run"]["clipped_commands"],
                 direct_peaks=old["beam"]["peaks"],frozen_policy_request=old["request"],
                 frozen_policy_command=old["gate"],reference_knots=path,periods=periods,
                 status="blocked_by_prior_waypoint",run=None,beam=None)
        blocked=bool(rows) and rows[-1]["status"]!="pass"
        rows.append(row)
        if blocked:
            continue
        run=execute(arm,q,v,path,periods,old["goal_m"])
        beam=SCHEDULE.parent.beam.evaluate(arm,run,1e5,.5e-6)
        row.update(run=run,beam={k:w for k,w in beam.items() if k!="samples"},
                   status=beam["status"] if run["completed"] else "stopped")
        for j,s in enumerate(run["trace"]):
            if i and j==0:
                continue
            pairs=[p for p in parent.stock.geometry.contacts(arm,s["q_rad"],kernel) if not p["adjacent"]]
            poses.append(dict(tick=i*20+j,state_id=parent.digest([case["identities"]["plant"],s["q_rad"]]),pairs=pairs))
        q,v=map(np.array,(run["trace"][-1]["q_rad"],run["trace"][-1]["qd_rad_s"]))
    return dict(schema="daedalus.sequential_detour_replay.v1",optimizer_sha256=SOURCE_SHA,direct_replay_sha256=parent.REPLAY_SHA,
                direct_tick_stock_sha256=TICK_SHA,route=case["route"],identities=case["identities"],protocol=direct["protocol"],
                rows=rows,achieved_stock=poses,direct_overlap_ticks=[r["tick"] for r in control_stock["rows"]
                        if any(p["status"]!="positive_gap" for p in r["pairs"])])


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,indent=2,allow_nan=False))
