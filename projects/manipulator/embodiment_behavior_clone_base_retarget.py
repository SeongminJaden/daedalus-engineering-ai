"""Position-only IK of the frozen learned commands in the fixed task frame."""
import json
from itertools import combinations

import numpy as np
from scipy.spatial.transform import Rotation
from core.assembly import forward_kinematics
from . import embodiment_behavior_clone_base_replay as replay
from . import embodiment_behavior_clone_pose_support as support
from .embodiment_ik import solve_position

fb = replay.fb
SOURCE = "embodiment-behavior-clone-base-replay-v1.json"
SOURCE_SHA = "99d1bd7f9edd03325073dd5f584a5ff817f22be1fd84cb88cb3f1f03a7b7dd39"
SHIFT = np.array([0., support.LIFT_M, 0.])


def path_screen(arm, knots, fixed_stand_start):
    names = [j.child for j in arm.ordered_joints()]
    _, (c,axes,half) = support.prev.boxes(arm, fixed_stand_start, names)
    stand = (c-axes[:,1]*(half[1]+SHIFT[1]/2), axes, np.array([half[0],SHIFT[1]/2,half[2]]))
    worst = {}
    def record(key, margin, tick, links):
        if key not in worst or margin<worst[key]["margin_m"]:
            worst[key] = dict(margin_m=float(margin),time_s=tick/96,links=links)
    ticks = 48*(len(knots)-1)
    for tick in range(ticks+1):
        seg = min(tick//48,len(knots)-2)
        q = fb.dynamics.quintic(knots[seg],knots[seg+1],(tick-48*seg)/48,.5)[0]
        stock, pedestal = support.prev.boxes(arm,q,names)
        stock[names[0]] = pedestal
        for name in names[1:]:
            record("ground",SHIFT[1]+support.prev.ground_gap(stock[name]),tick,[name])
            sat = support.prev.box_projection_margin(*stock[name],*stand)
            record("stand",sat["projection_margin_m"]-sat["roundoff_guard_m"],tick,[name])
        for i,j in combinations(range(len(names)),2):
            if j>i+1:
                sat = support.prev.box_projection_margin(*stock[names[i]],*stock[names[j]])
                record("nonadjacent",sat["projection_margin_m"]-sat["roundoff_guard_m"],tick,[names[i],names[j]])
    travel = min(min(knots[:,i].min()-j.lower_limit,j.upper_limit-knots[:,i].max())
                 for i,j in enumerate(arm.actuated_joints()))
    return dict(sample_count=ticks+1,worst=worst, minimum_continuous_travel_margin_rad=float(travel),
                passes=bool(travel>=0 and all(v["margin_m"]>0 for v in worst.values())))


def solve_knots(arm, knots, commands, goals):
    seed = knots[0]
    rows = []
    for i,(q,command,goal) in enumerate(zip(knots,commands,goals,strict=True)):
        original = forward_kinematics(arm,q).tool
        ik = solve_position(arm,command-SHIFT,seed,.0001,[10.]*arm.dof,70,2700.)
        current = forward_kinematics(arm,ik["retarget_q_rad"]).tool
        if ik["position_status"]=="reached":
            seed = ik["retarget_q_rad"]
        rows.append(dict(time_s=i*.5, original_q_rad=q.tolist(), world_command_m=command.tolist(),
                         world_task_goal_m=goal.tolist(), raised_base_command_m=(command-SHIFT).tolist(),ik=ik,
                         original_world_command_error_m=float(np.linalg.norm(original[:3,3]+SHIFT-command)),
                         original_world_goal_error_m=float(np.linalg.norm(original[:3,3]+SHIFT-goal)),
                         retarget_world_goal_error_m=float(np.linalg.norm(current[:3,3]+SHIFT-goal)),
                         retarget_world_command_residual_m=(current[:3,3]+SHIFT-command).tolist(),
                         orientation_change_rad=float(Rotation.from_matrix(current[:3,:3]@original[:3,:3].T).magnitude())))
    return rows


def study():
    src = fb.dynamics.load(SOURCE,SOURCE_SHA)
    _,_,pair,_,_,arm,key = replay.source.matched.inputs()
    task = next(t for t in fb.bc.tasks("development") if t["task_id"]==pair["task_id"])
    policy = pair["policies"]["learned"]
    digest = fb.bc._digest([pair["design_sha256"],task["task_id"],"learned",policy["knots"]])
    alignment = fb.dynamics.load(replay.ARCHIVE,replay.SHA)
    if (src["alignment_sha256"]!=replay.SHA or alignment["plant_sha256"]!=key or src["trajectory_sha256"]!=digest
        or task["xyz_m"][1:]!=[m["goal_m"] for m in policy["moves"]] or src["base_lift_m"]!=SHIFT[1]):
        raise ValueError("Changed alignment, command, task or lift")
    knots = np.array([k["q_rad"] for k in policy["knots"]])
    commands = np.array([task["xyz_m"][0]]+[m["command_m"] for m in policy["moves"]])
    rows = solve_knots(arm,knots,commands,np.array(task["xyz_m"]))
    all_solved = all(r["ik"]["success"] for r in rows)
    path = path_screen(arm,np.array([r["ik"]["retarget_q_rad"] for r in rows]),knots[0]) if all_solved else None
    return fb.bc.seal(dict(schema="daedalus.bc_base_retarget.v1",source_sha256=SOURCE_SHA,plant_sha256=key,
        trajectory_sha256=digest, task_id=task["task_id"],split="development",lift_m=SHIFT[1], rows=rows,
        original_path=path_screen(arm,knots,knots[0]),retarget_path=path,all_knots_pass=all_solved,
        passes=bool(all_solved and path["passes"]),scope="Frozen learned Cartesian commands and independent task "
        "goals retain their original world coordinates. Targets are position-only; orientation change is diagnostic. "
        "Position tolerance 0.1 mm, static torque cap 10 Nm. Warm starts follow each reached knot. Joint "
        "limits hold continuously along monotone rest-to-rest quintics, while clearance uses sampled outer boxes "
        "at 96 Hz with the same fixed square stand orientation and aligned vertical base. Initial access motion "
        "to the new start, continuous collision, feedback and dynamic torque remain unassessed."))


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
