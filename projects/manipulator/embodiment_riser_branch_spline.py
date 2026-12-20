"""Continuous joint extrema and sampled gravity/FK for exploratory riser branch 1 to 4."""
import json
import numpy as np
from scipy.interpolate import CubicHermiteSpline

from . import embodiment_riser_branch_continuation as continuation
from .embodiment_fixture_slopes import extrema, task_twist

ep=continuation.ep
PARENT="embodiment-riser-branch-continuation-v1.json"
PARENT_SHA="91c4c15ba7deaba12e44ce45b8d50ad0dd602e6dbcbda6a65a81ace2fc5fbae1"
SUBDIVISIONS=32


def joint_ranges(spline,joints,rules):
    rows=[]
    for j,joint in enumerate(joints):
        data=np.array([extrema(spline.c[:,i,j],h) for i,h in enumerate(np.diff(spline.x))])
        lo,hi=float(data[:,0,0].min()),float(data[:,0,1].max())
        speed,acc=np.abs(data[:,1:]).max(axis=(0,2)).tolist()
        margin=min(lo-joint.lower_limit,joint.upper_limit-hi)
        rows.append(dict(name=joint.name,min_rad=lo,max_rad=hi,limit_margin_rad=margin,peak_speed_rad_s=speed,
                         peak_accel_rad_s2=acc,passes=margin>=0 and speed<=rules["speed_limit_rad_s"] and acc<=rules["acceleration_limit_rad_s2"]))
    return rows


def study():
    peak=ep.peak
    parent=peak.ref.frozen(PARENT,PARENT_SHA)
    path,=(c for c in parent["cases"] if c["start_solution_index"]==1 and c["finish_solution_index"]==4 and c["sampled_checks_pass"])
    origin=peak.ref.frozen(continuation.branches.PARENT,continuation.branches.PARENT_SHA)
    manifest,p=ep.cmds.qualification.assets()
    task,=(t for t in manifest["tasks"] if t["task_sha256"]==parent["task_sha256"])
    _,design,base=next(t for t in ep.cmds.qualification.frozen_arms() if t[0]=="candidate")
    if design["design_sha256"]!=p["embodiment"]["reference_candidate_sha256"]:
        raise ValueError("Unexpected reference arm")
    arm=peak.beam.section_arm(base,origin["section_mm"])
    mesh=peak.ref.frozen("embodiment-fixture-beam-convergence-v1.json",peak.BEAM_SHA)
    ga=mesh["shear_area_factor"]*mesh["assumed_isotropic_shear_modulus_pa"]
    duration=parent["reference_duration_s"]
    knots=path["knots"]
    intervals=len(knots)-1
    times=np.linspace(0.,duration,len(knots))
    targets=ep.cmds.qualification.waypoints(*[(k,task[k]["position_m"],task[k]["extrinsic_xyz_deg"]) for k in ("start","finish")],intervals*SUBDIVISIONS)
    q=np.array([r["q_rad"] for r in knots])
    rates=np.array([np.linalg.solve(ep.cmds.geometric_jacobian(arm,v),task_twist(targets[0],targets[-1],t/duration,duration)) for v,t in zip(q,times,strict=True)])
    spline=CubicHermiteSpline(times,q,rates)
    joints=joint_ranges(spline,arm.actuated_joints(),p["qualification"])
    samples=[]
    for target in targets:
        time_s=target["time_fraction"]*duration
        pose=spline(time_s)
        fk=peak.beam.forward_kinematics(arm,pose).tool
        err=ep.pose_error(fk,target["position_base_m"],np.array(target["rotation_base"]))
        state=dict(tick=target["index"],time_s=time_s,q_rad=pose.tolist(),velocity_rad_s=[0.]*arm.dof,acceleration_rad_s2=[0.]*arm.dof)
        response=peak.scenario(base,origin["section_mm"],state,origin["physical_payload_kg"],origin["payload_com_tool_m"],
                               ga,origin["effective_support_nm_rad"],origin["limit_m"])
        index=target["index"]
        if index%SUBDIVISIONS==0 and abs(response["norm_m"]-knots[index//SUBDIVISIONS]["static_displacement_m"])>1e-15:
            raise ValueError("Knot gravity differs from continuation")
        samples.append(dict(index=index,time_s=time_s,position_error_m=err["position_m"],orientation_error_rad=err["orientation_rad"],
                            static_displacement_m=response["norm_m"]))
    return dict(schema="daedalus.riser_branch_spline.v1",use="exploratory_reuse",parent_sha256=PARENT_SHA,task_sha256=task["task_sha256"],
                branch=[1,4],duration_s=duration,method="Joint cubic Hermite with full-pose Jacobian slopes from the registered quintic Cartesian reference.",
                times_s=times.tolist(),q_rad=q.tolist(),rates_rad_s=rates.tolist(),joints=joints,
                continuous_joint_checks_pass=all(r["passes"] for r in joints),speed_limit_rad_s=p["qualification"]["speed_limit_rad_s"],
                acceleration_limit_rad_s2=p["qualification"]["acceleration_limit_rad_s2"],samples=samples,
                peaks={key:max(samples,key=lambda s:s[key]) for key in ("position_error_m","orientation_error_rad","static_displacement_m")},
                sampled_gravity_pass=all(s["static_displacement_m"]<=origin["limit_m"] for s in samples),
                limit_m=origin["limit_m"],scope="Continuous polynomial joint checks include both acceleration limits at each knot. "
                "FK and stationary gravity sampled at 32 subdivisions per segment. Collision, loaded dynamics and closed-loop tracking remain unassessed.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
