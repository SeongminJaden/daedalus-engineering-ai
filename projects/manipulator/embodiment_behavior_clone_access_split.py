"""Compare intermediate fixed move/pause allocation at the frozen task-entry time."""
from concurrent.futures import ProcessPoolExecutor
import json
import numpy as np

from . import embodiment_behavior_clone_access_matched as matched

replay, fb, model = matched.replay, matched.fb, matched.model
SOURCE = "embodiment-behavior-clone-access-matched-v1.json"
SOURCE_SHA = "d21dc11bbf7435f3b929dfdc8c212f064ea62943fa3dbfd95c39782fae03ebd5"
MOVE, PAUSE = 116, 20


def fixed_pause(arm,state,goal,steps,delta,count):
    """Observe all hold ticks, including entry and exit, irrespective of readiness."""
    trace,poses=[],[]
    dz=np.zeros(arm.dof)
    hold=[(goal,dz,dz)]*2
    xyz=matched.forward_kinematics(arm,goal).tool_position()
    headroom,clips,status=10.,0,"complete"
    for tick in range(count+1):
        q,v=state
        poses.append(q.copy())
        trace.append(dict(tick=tick,position_norm_m=float(np.linalg.norm(matched.forward_kinematics(arm,q).tool_position()-xyz)),
                          speed_m_s=float(np.linalg.norm(matched.position_jacobian(arm,q)@v))))
        if tick==count:
            break
        state,_,_,row=replay.phase(arm,state,hold,steps,delta)
        headroom=min(headroom,row["requested_headroom_nm"])
        clips+=row["clipped_updates"]
        status=row["termination"]
        if status!="complete":
            break
    return state,poses,dict(trace=trace,dwell=matched.settled.rule.dwell(trace),termination=status,
                            requested_headroom_nm=headroom,clipped_updates=clips)


def run(steps):
    prior=fb.dynamics.load(SOURCE,SOURCE_SHA)
    base=fb.dynamics.load(matched.SOURCE,matched.SOURCE_SHA)
    access=fb.dynamics.load(replay.SOURCE,replay.SOURCE_SHA)
    pose=fb.dynamics.load(replay.prior.SOURCE,access["pose_sha256"])
    goals_archive=fb.dynamics.load(replay.prior.replay.SOURCE,pose["position_archive_sha256"])
    _,_,pair,_,_,arm,key=model.source.matched.inputs()
    hz=str(steps*fb.HZ)
    controls=prior["rates_hz"][hz]
    original=np.array([k["q_rad"] for k in pair["policies"]["learned"]["knots"]])
    full=np.array([r["q_rad"] for r in pose["pose_knots"]])
    goals=np.array([r["world_task_goal_m"] for r in goals_archive["rows"]])
    start,end=np.array(access["routes"]["direct"]["knots_rad"])
    initial=(start,np.zeros(arm.dof))
    if (prior["source_sha256"]!=matched.SOURCE_SHA or controls["initial_state_sha256"]!=fb.bc._digest([s.tolist() for s in initial])
        or prior["pre_task_ticks"]!=MOVE+PAUSE or key!=pose["plant_sha256"] or not np.array_equal(end,full[0])):
        raise ValueError("Initial state, clock, plant or start pose changed")
    delta=model.yaw_delta(arm.link("base_column"),model.source.DENSITY)
    refs=[fb.dynamics.quintic(start,end,j/MOVE,MOVE/fb.HZ) for j in range(MOVE+1)]
    state,poses,cmd,move=replay.phase(arm,initial,refs,steps,delta)
    complete=move["termination"]=="complete"
    move["clearance"]=replay.clearance.compare(arm,original[0],poses,cmd,complete)
    row=dict(initial_state_sha256=controls["initial_state_sha256"],move=move,pause=None,entry=None,task=None)
    if not complete:
        return row
    state,poses,pause=fixed_pause(arm,state,end,steps,delta,PAUSE)
    complete=pause["termination"]=="complete"
    pause["clearance"]=replay.clearance.compare(arm,original[0],poses,[end]*(PAUSE+1),complete)
    row["pause"]=pause
    if not complete:
        return row
    row["entry"]=matched.entry(arm,state,goals[0])
    task_ref=[fb.reference(full,tick) for tick in range(73)]
    _,poses,cmd,task=replay.phase(arm,state,task_ref,steps,delta)
    task.update(replay.prior.replay.score(arm,poses,original,full,goals))
    complete=task["termination"]=="complete"
    task["clearance"]=replay.clearance.compare(arm,original[0],poses,cmd,complete)
    task["fixed_goal_error_m"]=task["knot_errors"][-1]["task_error_m"] if complete else None
    task["checks"]=dict(completed=complete,tracking=complete and task["commanded_path_tracking_rms_m"]<=fb.GOAL_TOL_M,
        endpoint=complete and task["fixed_goal_error_m"]<=fb.GOAL_TOL_M,actuator=task["clipped_updates"]==0,
        clearance=task["clearance"]["observed_sampled_pass"])
    task["knot_checks"]=matched.settled.knot_checks(task["knot_errors"])
    row.update(task=task,whole_cycle=matched.envelope([move,pause,task]),comparisons={})
    for name,entry,old,cycle in (
        ("move_136",controls["entry"],controls["task"],controls["long_direct_whole_cycle"]),
        ("move_96_hold_40",controls["settled_entry"],base["rates_hz"][hz]["settled_task"],controls["settled_whole_cycle"])):
        row["comparisons"][name]=dict(entry_speed_minus_control_m_s=row["entry"]["tcp_speed_m_s"]-entry["tcp_speed_m_s"],
            task_minus_control=replay.prior.difference(task,old),control_knot_checks=old["knot_checks"],
            control_whole_cycle=cycle)
    return row


def study():
    with ProcessPoolExecutor(max_workers=2) as pool:
        rates=dict(zip(("192","384"),pool.map(run,(4,8)),strict=True))
    rule=matched.settled.rule
    return fb.bc.seal(dict(schema="daedalus.bc_access_split.v1",source_sha256=SOURCE_SHA,
        settling_sha256=matched.SOURCE_SHA,move_ticks=MOVE,pause_ticks=PAUSE,control_hz=fb.HZ,rates_hz=rates,
        dwell_limits=dict(position_m=rule.POSITION_LIMIT_M,speed_m_s=rule.SPEED_LIMIT_M_S,
                          continuous_sample_span_ticks=rule.DWELL_TICKS),
        scope="Fixed 116-tick quintic then 20-tick hold, followed by the full-pose task regardless of dwell "
              "eligibility. Observed dwell uses consecutive stationary reference ticks only. Joint state "
              "continues without reset. Independent 1 mm knot checks and whole-cycle sampled margins compared "
              "against frozen equal-time 136/0 and 96/40. Swept clearance and physical hardware unverified."))


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
