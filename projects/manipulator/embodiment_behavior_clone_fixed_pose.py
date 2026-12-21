"""Full-pose kinematics on the raised aligned arm at the frozen fixed workpiece."""
import json

import numpy as np
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation
from core.assembly import forward_kinematics, joint_torques
from . import embodiment_behavior_clone_fixed_replay as previous
from .embodiment_pose import ANG_TOL, POS_TOL

fb, position = previous.fb, previous.previous
SOURCE = "embodiment-behavior-clone-fixed-replay-v1.json"
SOURCE_SHA = "507b244e8f87f2b3604a078c07a6e528bf12775f858f3c08b66e3b0fd16d7027"


def solve(arm, targets, seed):
    joints = arm.actuated_joints()
    bounds = ([j.lower_limit for j in joints], [j.upper_limit for j in joints])
    records = []
    last = None
    for index, (world, rot) in enumerate(targets):
        def residual(q):
            tcp = forward_kinematics(arm,q).tool
            return np.r_[tcp[:3,3]+position.SHIFT-world,
                         Rotation.from_matrix(rot @ tcp[:3,:3].T).as_rotvec()]
        fit = least_squares(residual,seed,bounds=bounds,max_nfev=160,xtol=1e-12,ftol=1e-12,gtol=1e-12)
        p,r = residual(fit.x).reshape(2,3)
        within = arm.within_limits(fit.x,tol=0.)
        reached = bool(np.linalg.norm(p)<=POS_TOL and np.linalg.norm(r)<=ANG_TOL and within)
        headroom = 10.-float(max(abs(joint_torques(arm,fit.x,2700.))))
        records.append(dict(knot=index,time_s=index*.5,seed_knot=last,world_command_m=world.tolist(),
             world_rotation=rot.tolist(),q_rad=fit.x.tolist(),position_residual_m=p.tolist(),
             position_error_m=float(np.linalg.norm(p)),orientation_error_rad=float(np.linalg.norm(r)),
             within_joint_limits=within,nfev=fit.nfev,reached=reached,static_headroom_nm=headroom))
        if reached:
            seed,last = fit.x,index
    return records


def path(arm, knots, original):
    screen = position.path_screen(arm,knots,original[0])
    excursions = abs(np.diff(knots,axis=0))
    i,j = np.unravel_index(np.argmax(excursions),excursions.shape)
    worst = dict(position_m=0.,rotation_rad=0.)
    for tick in range(145):
        seg=min(tick//48,2)
        u=(tick-seg*48)/48
        poses = [forward_kinematics(arm,fb.dynamics.quintic(k[seg],k[seg+1],u,.5)[0]).tool
                 for k in (knots,original)]
        current, reference = poses
        worst["position_m"]=max(worst["position_m"],float(np.linalg.norm(current[:3,3]+position.SHIFT-reference[:3,3])))
        worst["rotation_rad"]=max(worst["rotation_rad"],float(Rotation.from_matrix(reference[:3,:3]@current[:3,:3].T).magnitude()))
    return dict(**screen,max_unwrapped_step_rad=float(excursions[i,j]),limiting_segment=int(i),
                limiting_joint=arm.actuated_joints()[j].name,per_joint_travel_rad=np.sum(excursions,axis=0).tolist(),
                max_error_vs_original_unraised_fk_samples=worst)


def study():
    parent = fb.dynamics.load(SOURCE,SOURCE_SHA)
    loaded = fb.dynamics.load(previous.SOURCE,previous.SOURCE_SHA)
    _,_,pair,_,_,arm,key=previous.model.source.matched.inputs()
    if (parent["source_sha256"]!=previous.SOURCE_SHA or key!=loaded["plant_sha256"] or
        pair["task_id"]!=loaded["task_id"] or not loaded["passes"]):
        raise ValueError("Changed development task, plant or prior solve")
    original = np.array([r["original_q_rad"] for r in loaded["rows"]])
    targets = [(np.array(row["world_command_m"]),forward_kinematics(arm,q).tool[:3,:3])
               for row,q in zip(loaded["rows"],original,strict=True)]
    full = solve(arm,targets,original[0])
    full_path = path(arm,np.array([r["q_rad"] for r in full]),original) if all(r["reached"] for r in full) else None
    position_path = path(arm,np.array([r["ik"]["retarget_q_rad"] for r in loaded["rows"]]),original)
    if any(position_path[k]!=v for k,v in loaded["retarget_path"].items()):
        raise ValueError("Position-only clearance replay differs")
    return fb.bc.seal(dict(schema="daedalus.bc_fixed_pose.v1",source_sha256=SOURCE_SHA,
        position_archive_sha256=previous.SOURCE_SHA,task_id=pair["task_id"],split="development",plant_sha256=key,
        original_trajectory_sha256=loaded["trajectory_sha256"],position_tolerance_m=POS_TOL,
        angle_tolerance_rad=ANG_TOL,pose_knots=full,full_pose_path=full_path,position_only_path=position_path,
        position_only_max_knot_errors=dict(position_m=max(r["ik"]["retarget_error_m"] for r in loaded["rows"]),
            orientation_rad=max(r["orientation_change_rad"] for r in loaded["rows"])),
        passes=bool(full_path and full_path["passes"] and all(r["static_headroom_nm"]>=0 for r in full)),
        scope="Use archived learned world positions and original FK tool rotations, bounded at 160 solver function evaluations per "
              "knot, warm-starting at the original first joint pose then the preceding solved pose. Rejected "
              "knots remain in output. Branch continuity is described by unwrapped joint steps without an "
              "invented jump threshold. Sample interpolation is compared with original unraised FK. "
              "Stand and pedestal are fixed to the previous installation. Joint travel extrema are analytic; "
              "geometry and inter-knot pose errors are sampled at 96 Hz. Initial access, dynamic replay, "
              "continuous clearance and hardware remain unassessed."))


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
