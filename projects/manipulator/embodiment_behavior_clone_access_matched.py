"""One longer direct approach versus the archived move and hold at equal task entry time."""
from concurrent.futures import ProcessPoolExecutor
import json

import numpy as np
from core.assembly import forward_kinematics, position_jacobian
from . import embodiment_behavior_clone_access_settling as settled

replay,fb,model=settled.replay,settled.fb,settled.model
SOURCE="embodiment-behavior-clone-access-settling-v1.json"
SOURCE_SHA="1f245b5c0cc095d716affea9c056f0f9844a21409c325283176255273ace2043"
TICKS=136


def entry(arm,state,goal):
    q,v=map(np.asarray,state)
    pose=forward_kinematics(arm,q).tool.copy()
    pose[:3,3]+=replay.prior.replay.previous.SHIFT
    return dict(q_rad=q.tolist(),v_rad_s=v.tolist(),world_tcp_transform=pose.tolist(),
                task_position_error_m=float(np.linalg.norm(pose[:3,3]-goal)),
                tcp_speed_m_s=float(np.linalg.norm(position_jacobian(arm,q)@v)),
                max_joint_speed_rad_s=float(max(abs(v))))


def envelope(phases):
    return dict(torque_headroom_nm=min(p["requested_headroom_nm"] for p in phases),
                clips=sum(p["clipped_updates"] for p in phases),
                minimum_observed_m={c:min(p["clearance"]["minima"]["observed"][c]["margin_m"] for p in phases)
                                    for c in ("ground","stand","nonadjacent")})


def run(steps):
    src=fb.dynamics.load(SOURCE,SOURCE_SHA)
    prior=fb.dynamics.load(settled.SOURCE,src["source_sha256"])
    access=fb.dynamics.load(replay.SOURCE,prior["source_sha256"])
    pose=fb.dynamics.load(replay.prior.SOURCE,access["pose_sha256"])
    targets=fb.dynamics.load(replay.prior.replay.SOURCE,pose["position_archive_sha256"])
    _,_,pair,_,_,arm,key=model.source.matched.inputs()
    hz=str(steps*fb.HZ)
    old=src["rates_hz"][hz]
    direct=prior["rates_hz"][hz]
    original=np.array([k["q_rad"] for k in pair["policies"]["learned"]["knots"]])
    full=np.array([r["q_rad"] for r in pose["pose_knots"]])
    start,end=np.asarray(access["routes"]["direct"]["knots_rad"])
    goals=np.array([r["world_task_goal_m"] for r in targets["rows"]])
    if (key!=pose["plant_sha256"] or not np.array_equal(full[0],end) or
        old["handoff_sha256"]!=fb.bc._digest(direct["handoff"]) or old["hold"]["status"]!="confirmed" or
        (old["hold"]["confirmed_dwell_s"]+access["duration_s"])*fb.HZ!=TICKS):
        raise ValueError("Different endpoints, handoff or elapsed time")
    delta=model.yaw_delta(arm.link("base_column"),model.source.DENSITY)
    refs=[fb.dynamics.quintic(start,end,j/TICKS,TICKS/fb.HZ) for j in range(TICKS+1)]
    initial=(start,np.zeros(arm.dof))
    state,poses,cmd,approach=replay.phase(arm,initial,refs,steps,delta)
    complete=approach["termination"]=="complete"
    approach["clearance"]=replay.clearance.compare(arm,original[0],poses,cmd,complete)
    baseline=old["settled_task"]
    old_entry=entry(arm,[old["selected_state"][k] for k in ("q_rad","v_rad_s")],goals[0])
    if not np.isclose(old_entry["tcp_speed_m_s"],old["hold"]["trace"][-1]["speed_m_s"],atol=1e-14,rtol=0):
        raise ValueError("Hold entry speed differs")
    row=dict(initial_state_sha256=fb.bc._digest([s.tolist() for s in initial]),approach=approach,
             settled_entry=old_entry,settled_task_checks=baseline["checks"],settled_knot_checks=baseline["knot_checks"],
             settled_whole_cycle=envelope([direct["approach"],old["hold"],baseline]),task=None,entry=None)
    if not complete:
        return row
    row["entry"]=entry(arm,state,goals[0])
    task_refs=[fb.reference(full,j) for j in range(73)]
    _,poses,cmd,task=replay.phase(arm,state,task_refs,steps,delta)
    if not np.array_equal(poses[0],state[0]):
        raise ValueError("Entry state changed")
    task.update(replay.prior.replay.score(arm,poses,original,full,goals))
    complete=task["termination"]=="complete"
    task["fixed_goal_error_m"]=task["knot_errors"][-1]["task_error_m"] if complete else None
    task["clearance"]=replay.clearance.compare(arm,original[0],poses,cmd,complete)
    task["checks"]=dict(completed=complete,actuator=task["clipped_updates"]==0,
        tracking=complete and task["commanded_path_tracking_rms_m"]<=fb.GOAL_TOL_M,
        endpoint=complete and task["fixed_goal_error_m"]<=fb.GOAL_TOL_M,clearance=task["clearance"]["observed_sampled_pass"])
    task["knot_checks"]=settled.knot_checks(task["knot_errors"])
    task["minus_settled"]=replay.prior.difference(task,baseline)
    row.update(task=task,long_direct_whole_cycle=envelope([approach,task]))
    return row


def study():
    with ProcessPoolExecutor(max_workers=2) as pool:
        rates=dict(zip(("192","384"),pool.map(run,(4,8)),strict=True))
    return fb.bc.seal(dict(schema="daedalus.bc_access_matched.v1",source_sha256=SOURCE_SHA,
        controller_hz=fb.HZ,pre_task_ticks=TICKS,pre_task_duration_s=TICKS/fb.HZ,rates_hz=rates,
        scope="A single 136-update quintic from the same calibration hold at rest is compared to archived "
              "96-update access plus 40-update stationary settling. Both hand off physical joint state directly "
              "to the same 72-update task. No gate or dwell on the longer direct motion. Whole-cycle minima "
              "include the approach and task plus hold when present. Clearances are sampled at controller "
              "ticks. Orientation and speeds are diagnostic; physical hardware remains unassessed."))


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
