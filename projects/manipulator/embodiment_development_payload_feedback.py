"""Matched vs unloaded computed torque on the longest 4 mm inspection forearm."""
import json
from functools import partial
import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_development_payload_screen as study_load
from . import embodiment_behavior_clone_payload_terms as plant

SOURCE=("embodiment-development-payload-screen-v1.json",
        "8f50ddbf6370ab88a75bda8f5539c318641675073d237ff4d10527892f5f2f41")


def simulate(arm,refs,controller_mass,substeps,*,observe_state=None):
    q=np.array(refs[0]["q_rad"])
    v=np.array(refs[0]["qd_rad_s"])
    solve=partial(plant.acceleration,delta=0.,payload_kg=.25)
    rows=[]
    failure=None
    if observe_state is not None:
        observe_state(0,q.copy(),v.copy())
    for i,r in enumerate(refs):
        xyz=forward_kinematics(arm,q).tool_position()
        row=dict(step=i,q_rad=q.tolist(),v_rad_s=v.tolist(),target_error_m=float(np.linalg.norm(xyz-r["target_m"])),
                 reference_error_m=float(np.linalg.norm(xyz-r["tool_after_m"])),command=None)
        rows.append(row)
        if i==len(refs)-1:
            break
        a=(np.asarray(refs[i+1]["interval_qdd_rad_s2"])+plant.fb.KP*(r["q_rad"]-q)+plant.fb.KD*(r["qd_rad_s"]-v))
        tau=plant.torque(arm,q,v,a,None,delta=0.,payload_kg=controller_mass)
        applied=np.clip(tau,-10.,10.)
        row["command"]=dict(requested_nm=tau.tolist(),applied_nm=applied.tolist(),clipped=bool(np.any(applied!=tau)))
        for j in range(substeps):
            q,v=plant.fb.midpoint_step(arm,q,v,applied,.05/substeps,plant_acceleration=solve)
            if observe_state is not None:
                observe_state(i*substeps+j+1,q.copy(),v.copy())
            if not np.isfinite([q,v]).all() or not arm.within_limits(q,tol=0.):
                failure=dict(step=i,substep=j+1,q_rad=q.tolist() if np.isfinite(q).all() else None)
                break
        if failure:
            break
    errors=np.array([r["target_error_m"] for r in rows])
    return dict(controller_payload_kg=controller_mass,plant_payload_kg=.25,plant_hz=20*substeps,rows=rows,
                failure=failure,completed=failure is None,pass_ticks=int(np.sum(errors<=.005)),
                terminal_error_m=None if failure else errors[-1],full_path_passes=not failure and bool(np.all(errors<=.005)),
                clipped_commands=sum(r["command"]["clipped"] for r in rows if r["command"]))


def study():
    prior=study_load.prior
    read=prior.geom.task.postures.prior.load
    loaded=read(*SOURCE)
    frozen=read(*study_load.basis.SOURCE)
    c=next(c for c in frozen["cases"] if c["wall_mm"]==4 and c["forearm_change_m"]==.02)
    arm=prior.model._changed_forearm_length(prior.model.build_arm(),.02)
    if (c["design_sha256"]!=prior.model._digest(arm.model_dump(mode="json"))
            or not any(s["design_sha256"]==c["design_sha256"] for s in loaded["cases"])):
        raise ValueError("Changed long-arm design")
    refs=c["rollout"]
    result=dict(schema="daedalus.inspection_payload_feedback.v1",source_sha256=SOURCE[1],motion_sha256=study_load.basis.SOURCE[1],
                design_sha256=c["design_sha256"],reference_run_id=refs[0]["run_id"],reference_sha256=prior.model._digest(refs),
                initial_q_rad=refs[0]["q_rad"],initial_qd_rad_s=refs[0]["qd_rad_s"],selected_candidate_sha256=c["selected_candidate_sha256"],
                policy_sha256=refs[0]["policy_sha256"],demo_sha256=refs[0]["demo_sha256"],
                kp=plant.fb.KP,kd=plant.fb.KD,control_hz=20,torque_limit_nm=10.,
                runs=[simulate(arm,refs,m,n) for n in (10,20) for m in (0.,.25)],
                scope="Same prescribed joint reference from the frozen synthetic task, current physical state feedback, interval acceleration feedforward, zero-order-held torque. Both plants have 250 g at TCP, original inertia geometry (zero pedestal correction). Known payload diagnostic. No fresh IK policy decisions, structural response, collision feedback or hardware.")
    return dict(result,content_sha256=prior.model._digest(result))


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
