"""Bounded deterministic static endpoint posture search on an exploratory riser task."""
import json
import numpy as np
from scipy.optimize import least_squares
from scipy.stats import qmc

from . import embodiment_riser_endpoint_gravity as endpoints

PARENT="embodiment-riser-endpoint-gravity-v1.json"
PARENT_SHA="d2bc26c8d786cc7d2c4a0c2b3ef8e44466465965e05b682a0c55c8ef6b11d332"
DEDUP_RAD=1e-5
HALTON_COUNT=32


def seeds(low,high,original):
    grid=qmc.Halton(len(low),scramble=False)
    grid.fast_forward(1)
    return [("archived_ik",original),("joint_midpoint",((low+high)/2).tolist()),
            *((f"halton_{i+1}",q.tolist()) for i,q in enumerate(qmc.scale(grid.random(HALTON_COUNT),low,high)))]


def duplicate(solutions,q):
    for n,s in enumerate(solutions):
        delta=np.asarray(s["q_rad"])-q
        if np.max(np.abs(np.arctan2(np.sin(delta),np.cos(delta))))<=DEDUP_RAD:
            return n
    return None


def search(arm,reference,original,initial,rules,gravity):
    joints=arm.actuated_joints()
    low=np.array([j.lower_limit for j in joints])
    high=np.array([j.upper_limit for j in joints])
    position=np.array(reference["position_m"])
    rotation=endpoints.Rotation.from_euler("xyz",reference["extrinsic_xyz_deg"],degrees=True).as_matrix()
    def residual(q):
        t=endpoints.peak.beam.forward_kinematics(arm,q).tool
        return np.r_[t[:3,3]-position,endpoints.Rotation.from_matrix(rotation@t[:3,:3].T).as_rotvec()]
    attempts=[]
    solutions=[]
    for name,seed in seeds(low,high,original):
        fit=least_squares(residual,seed,bounds=(low,high),max_nfev=rules["ik_max_nfev_per_knot"],ftol=1e-12,xtol=1e-12,gtol=1e-12)
        q=fit.x
        fk=endpoints.peak.beam.forward_kinematics(arm,q).tool
        err=endpoints.pose_error(fk,position,rotation)
        within=arm.within_limits(q,tol=0.)
        solved=within and err["position_m"]<=rules["ik_position_limit_m"] and err["orientation_rad"]<=rules["ik_orientation_limit_rad"]
        index=None
        if solved:
            index=duplicate(solutions,q)
            if index is None:
                index=len(solutions)
                solutions.append(dict(q_rad=q.tolist(),fk_error=err,first_seed=name,gravity=gravity(q)))
        attempts.append(dict(seed_id=name,seed_q_rad=seed,result_q_rad=q.tolist(),nfev=fit.nfev,solver_status=fit.status,
                             fk_error=err,within_limits=within,status="solved" if solved else "unresolved",solution_index=index))
    if not solutions or attempts[0]["solution_index"]!=0 or not np.isclose(solutions[0]["gravity"]["norm_m"],initial,rtol=0,atol=1e-12):
        raise ValueError("Archived posture did not reproduce static gravity")
    return dict(attempts=attempts,solutions=solutions,solved_attempts=sum(a["status"]=="solved" for a in attempts),
                passing_solution_indices=[i for i,s in enumerate(solutions) if s["gravity"]["passes_at_specified_support"]])


def study():
    peak=endpoints.peak
    parent=peak.ref.frozen(PARENT,PARENT_SHA)
    manifest,p=endpoints.cmds.qualification.assets()
    task,=(t for t in manifest["tasks"] if t["task_sha256"]==parent["task_sha256"])
    _,design,arm=next(t for t in endpoints.cmds.qualification.frozen_arms() if t[0]=="candidate")
    if design["design_sha256"]!=p["embodiment"]["reference_candidate_sha256"]:
        raise ValueError("Unexpected candidate arm")
    physical=peak.beam.section_arm(arm,parent["section_mm"])
    mesh=peak.ref.frozen("embodiment-fixture-beam-convergence-v1.json",peak.BEAM_SHA)
    ga=mesh["shear_area_factor"]*mesh["assumed_isotropic_shear_modulus_pa"]
    def gravity(q):
        state=dict(tick=0,time_s=0.,q_rad=q.tolist(),velocity_rad_s=[0.]*arm.dof,acceleration_rad_s2=[0.]*arm.dof)
        return peak.scenario(arm,parent["section_mm"],state,parent["physical_payload_kg"],parent["payload_com_tool_m"],
                             ga,parent["effective_support_nm_rad"],parent["limit_m"])
    cases={}
    for name in ("start","finish"):
        old,=(r for r in parent["cases"] if r["endpoint"]==name and r["posture"]=="task_target_ik")
        cases[name]=search(physical,task[name],old["q_rad"],old["gravity"]["norm_m"],p["qualification"],gravity)
    return dict(schema="daedalus.riser_endpoint_branches.v1",use="exploratory_reuse",parent_sha256=PARENT_SHA,
                task_sha256=task["task_sha256"],section_mm=parent["section_mm"],physical_payload_kg=parent["physical_payload_kg"],
                effective_support_nm_rad=parent["effective_support_nm_rad"],limit_m=parent["limit_m"],cases=cases,
                rules=dict(max_nfev=p["qualification"]["ik_max_nfev_per_knot"],position_m=p["qualification"]["ik_position_limit_m"],
                           angle_rad=p["qualification"]["ik_orientation_limit_rad"],dedup_joint_rad=DEDUP_RAD,halton_count=HALTON_COUNT),
                scope="Same true task endpoint poses, static gravity on each distinct accepted joint solution. "
                      "Finite initial seeds provide incomplete branch coverage. Path continuity, collisions and dynamics unassessed.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
