"""Causal dwell after the recorded approach before full-pose feedback tracking."""
from concurrent.futures import ProcessPoolExecutor
import json
import numpy as np
from core.assembly import forward_kinematics, position_jacobian
from . import embodiment_behavior_clone_access_replay as replay
from . import embodiment_hold_dwell as rule

fb, model = replay.fb, replay.model
SOURCE="embodiment-behavior-clone-access-replay-v1.json"
SOURCE_SHA="c0a7ec77c990a9d64a1ed93e7732b9dead3c50e8a8ac9eaa99c45b132dbc05c0"
MAX_HOLD_TICKS=72


def settle(arm,state,target,steps,delta):
    desired=forward_kinematics(arm,target).tool_position()
    zeros=np.zeros(arm.dof)
    interval=[(target,zeros,zeros)]*2
    trace,poses=[],[]
    clipped=0
    margin=10.
    status="budget_exhausted"
    for tick in range(MAX_HOLD_TICKS+1):
        q,v=state
        poses.append(q.copy())
        trace.append(dict(tick=tick,position_norm_m=float(np.linalg.norm(forward_kinematics(arm,q).tool_position()-desired)),
                          speed_m_s=float(np.linalg.norm(position_jacobian(arm,q)@v))))
        evidence=rule.dwell(trace)
        if evidence["ever_qualified"]:
            status="confirmed"
            break
        if tick==MAX_HOLD_TICKS:
            break
        state,_,_,summary=replay.phase(arm,state,interval,steps,delta)
        clipped+=summary["clipped_updates"]
        margin=min(margin,summary["requested_headroom_nm"])
        if summary["termination"]!="complete":
            status=summary["termination"]
            break
    return state,poses,dict(status=status,trace=trace,rule_evidence=evidence,clipped_updates=clipped,
                            requested_headroom_nm=margin,confirmed_dwell_s=evidence["first_confirmed_s"])


def knot_checks(rows):
    errors=[r["task_error_m"] for r in rows]
    if any(r["time_s"]!=i*.5 for i,r in enumerate(rows)) or len(rows)>4:
        raise ValueError("Unexpected knot clock")
    return dict(errors_m=errors,passes_each=[x<=fb.GOAL_TOL_M for x in errors],
                passes_all=len(errors)==4 and all(x<=fb.GOAL_TOL_M for x in errors))


def run(steps):
    archive=fb.dynamics.load(SOURCE,SOURCE_SHA)
    access=fb.dynamics.load(replay.SOURCE,replay.SOURCE_SHA)
    pose=fb.dynamics.load(replay.prior.SOURCE,access["pose_sha256"])
    targets=fb.dynamics.load(replay.prior.replay.SOURCE,pose["position_archive_sha256"])
    _,_,pair,_,_,arm,key=model.source.matched.inputs()
    old=archive["rates_hz"][str(steps*fb.HZ)]
    if (archive["source_sha256"]!=replay.SOURCE_SHA or access["plant_sha256"]!=key or
        old["handoff"] is None or not old["approach"]["termination"]=="complete"):
        raise ValueError("Missing or incompatible archived handoff")
    original=np.array([k["q_rad"] for k in pair["policies"]["learned"]["knots"]])
    full=np.array([r["q_rad"] for r in pose["pose_knots"]])
    delta=model.yaw_delta(arm.link("base_column"),model.source.DENSITY)
    handoff=old["handoff"]
    state=tuple(np.array(handoff[k]) for k in ("q_rad","v_rad_s"))
    if not np.allclose(state[0]-full[0],handoff["joint_error_rad"],atol=1e-15,rtol=0):
        raise ValueError("Archived target changed")
    state,poses,hold=settle(arm,state,full[0],steps,delta)
    hold["clearance"]=replay.clearance.compare(arm,original[0],poses,[full[0]]*len(poses),hold["status"]=="confirmed")
    row=dict(handoff_sha256=fb.bc._digest(handoff),hold=hold,settled_task=None,
             immediate_knot_checks=knot_checks(old["task"]["knot_errors"]),immediate_inherited_checks=old["task"]["checks"])
    if hold["status"]!="confirmed":
        return row
    # Only the confirmed state is allowed into the task. No task score feeds the dwell.
    row["selected_state"]=dict(q_rad=state[0].tolist(),v_rad_s=state[1].tolist())
    refs=[fb.reference(full,tick) for tick in range(73)]
    _,poses,cmd,task=replay.phase(arm,state,refs,steps,delta)
    goals=np.array([r["world_task_goal_m"] for r in targets["rows"]])
    task.update(replay.prior.replay.score(arm,poses,original,full,goals))
    complete=task["termination"]=="complete"
    task["fixed_goal_error_m"]=task["knot_errors"][-1]["task_error_m"] if complete else None
    task["clearance"]=replay.clearance.compare(arm,original[0],poses,cmd,complete)
    task["checks"]=dict(completed=complete,actuator=task["clipped_updates"]==0,
        tracking=complete and task["commanded_path_tracking_rms_m"]<=fb.GOAL_TOL_M,
        endpoint=complete and task["fixed_goal_error_m"]<=fb.GOAL_TOL_M,
        clearance=task["clearance"]["observed_sampled_pass"])
    task["knot_checks"]=knot_checks(task["knot_errors"])
    task["minus_immediate"]=replay.prior.difference(task,old["task"])
    row["settled_task"]=task
    return row


def study():
    with ProcessPoolExecutor(max_workers=2) as pool:
        rates=dict(zip(("192","384"),pool.map(run,(4,8)),strict=True))
    return fb.bc.seal(dict(schema="daedalus.bc_access_settling.v1",source_sha256=SOURCE_SHA,rates_hz=rates,
        hold_budget_s=MAX_HOLD_TICKS/fb.HZ,position_limit_m=rule.POSITION_LIMIT_M,
        speed_limit_m_s=rule.SPEED_LIMIT_M_S,required_observation_span_s=rule.DWELL_TICKS/fb.HZ,
        task_knot_limit_m=fb.GOAL_TOL_M,scope="Known-state simulation starts from each rate's archived handoff. "
        "The first 48 Hz tick confirming a 250 ms run of in-limit TCP position error and linear speed "
        "releases the hold. No later task outcome selects dwell. No release on timeout. Hold and task "
        "share the resulting joint state. Four position knot gates are separate from inherited RMS and "
        "terminal checks. Angular errors and sampled clearance are diagnostics; hardware unverified."))


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
