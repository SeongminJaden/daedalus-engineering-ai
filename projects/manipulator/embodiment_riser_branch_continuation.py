"""Warm-start IK on the frozen Cartesian riser knots using each passing start posture."""
import json
import numpy as np
from scipy.optimize import least_squares

from . import embodiment_riser_endpoint_branches as branches

ep=branches.endpoints
PARENT="embodiment-riser-endpoint-branches-v1.json"
PARENT_SHA="872c09a97b423547b9a8acb9f2df5dc231114e81e68b6532e729086064b746d4"


def travel(q):
    delta=np.diff(np.asarray(q),axis=0)
    return dict(total_absolute_rad=np.abs(delta).sum(axis=0).tolist(),
                maximum_step_rad=float(np.max(np.abs(delta))) if delta.size else 0.)


def follow(start_index,starts,finishes,reference,arm,gravity,rules,duration):
    q=np.array(starts["solutions"][start_index]["q_rad"])
    joints=arm.actuated_joints()
    limits=([j.lower_limit for j in joints],[j.upper_limit for j in joints])
    rows=[]
    last=0
    for i,target in enumerate(reference):
        pos=np.array(target["position_base_m"])
        rot=np.array(target["rotation_base"])
        def residual(x):
            t=ep.peak.beam.forward_kinematics(arm,x).tool
            return np.r_[t[:3,3]-pos,ep.Rotation.from_matrix(rot@t[:3,:3].T).as_rotvec()]
        fit=least_squares(residual,q,bounds=limits,max_nfev=rules["ik_max_nfev_per_knot"],ftol=1e-12,xtol=1e-12,gtol=1e-12) if i else None
        candidate=fit.x if fit is not None else q
        fk=ep.peak.beam.forward_kinematics(arm,candidate).tool
        error=ep.pose_error(fk,pos,rot)
        gap=float(np.min(np.minimum(candidate-limits[0],limits[1]-candidate)))
        solved=(gap>=0 and error["position_m"]<=rules["ik_position_limit_m"] and error["orientation_rad"]<=rules["ik_orientation_limit_rad"])
        elapsed=(target["time_fraction"]-reference[last]["time_fraction"])*duration
        step=float(np.max(np.abs(candidate-q)))
        r=dict(index=i,seed_knot=last if i else None,q_rad=candidate.tolist(),fk_error=error,limit_margin_rad=gap,
               solved=solved,nfev=fit.nfev if fit is not None else 0,step_from_seed_rad=step,
               secant_speed_limit_pass=bool(step<=rules["speed_limit_rad_s"]*elapsed) if solved else None)
        if solved:
            q=candidate
            last=i
            g=gravity(q)
            r.update(static_displacement_m=g["norm_m"],static_pass=g["passes_at_specified_support"])
        rows.append(r)
    complete=all(r["solved"] for r in rows)
    finish=next((i for i,s in enumerate(finishes["solutions"]) if np.max(np.abs(q-s["q_rad"]))<=branches.DEDUP_RAD),None) if rows[-1]["solved"] else None
    observed=[r for r in rows if r["solved"]]
    peak=max(observed,key=lambda r:r["static_displacement_m"]) if observed else None
    return dict(start_solution_index=start_index,finish_solution_index=finish,all_knots_solved=complete,
                sampled_checks_pass=bool(complete and finish in finishes["passing_solution_indices"] and
                                         all(r["static_pass"] and r["secant_speed_limit_pass"] for r in rows)),
                travel=travel([r["q_rad"] for r in rows]) if complete else None,
                peak_displacement_m=peak["static_displacement_m"] if peak else None,peak_knot=peak["index"] if peak else None,knots=rows)


def study():
    peak=ep.peak
    parent=peak.ref.frozen(PARENT,PARENT_SHA)
    origin=peak.ref.frozen(branches.PARENT,branches.PARENT_SHA)
    manifest,protocol=ep.cmds.qualification.assets()
    qual=peak.ref.frozen(ep.cmds.QUAL,ep.cmds.QUAL_SHA)
    path,=(t for t in qual["tasks"] if t["task_sha256"]==parent["task_sha256"])
    _,design,arm=next(t for t in ep.cmds.qualification.frozen_arms() if t[0]=="candidate")
    if design["design_sha256"]!=qual["reference_candidate_sha256"]:
        raise ValueError("Unexpected candidate arm")
    physical=peak.beam.section_arm(arm,parent["section_mm"])
    mesh=peak.ref.frozen("embodiment-fixture-beam-convergence-v1.json",peak.BEAM_SHA)
    ga=mesh["shear_area_factor"]*mesh["assumed_isotropic_shear_modulus_pa"]
    def gravity(q):
        state=dict(tick=0,time_s=0.,q_rad=q.tolist(),velocity_rad_s=[0.]*arm.dof,acceleration_rad_s2=[0.]*arm.dof)
        return peak.scenario(arm,parent["section_mm"],state,parent["physical_payload_kg"],origin["payload_com_tool_m"],
                             ga,parent["effective_support_nm_rad"],parent["limit_m"])
    starts,finishes=parent["cases"]["start"],parent["cases"]["finish"]
    duration=manifest["reference"]["transfer_s"]
    rows=[follow(i,starts,finishes,path["reference"],physical,gravity,protocol["qualification"],duration)
          for i in starts["passing_solution_indices"]]
    return dict(schema="daedalus.riser_branch_continuation.v1",use="exploratory_reuse",parent_sha256=PARENT_SHA,
                qualification_sha256=ep.cmds.QUAL_SHA,task_sha256=path["task_sha256"],reference_duration_s=duration,
                comparison="Physical joint coordinates without wrapping; secant speeds are necessary conditions only.",
                knots_per_path=len(path["reference"]),cases=rows,passing_paths=sum(r["sampled_checks_pass"] for r in rows),
                scope="Static gravity at sampled IK postures only; continuous Cartesian tracking, intervening loads, "
                      "joint rates/accelerations, dynamic response and collisions remain unassessed.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
