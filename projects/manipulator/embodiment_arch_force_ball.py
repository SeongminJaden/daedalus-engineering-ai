"""Isotropic static tool-force budget under the synthetic arm's joint torque clamp."""
import json
import numpy as np
from core.assembly import position_jacobian
from physics.dynamics.equations import gravity_torques
from . import embodiment_arch_origin_wall as origin


def ball(jac,holding,limits):
    """Largest radius satisfying |holding + J.T @ force| <= limits for all forces in ball."""
    jac,holding,limits=map(lambda x:np.asarray(x,dtype=float),(jac,holding,limits))
    if (jac.ndim!=2 or jac.shape[0]!=3 or holding.shape!=(jac.shape[1],) or limits.shape!=holding.shape
            or any(not np.isfinite(x).all() for x in (jac,holding,limits)) or np.any(limits<=0)):
        raise ValueError("Expected finite 3-by-joint Jacobian, holding torques and positive limits")
    margin=limits-abs(holding)
    if np.any(margin<0):
        return dict(status="gravity_exceeds_clamp",radius_n=None)
    norm=np.linalg.norm(jac,axis=0)
    active=np.flatnonzero(norm>0)
    if not len(active):
        return dict(status="no_joint_torque_bound",radius_n=None)
    j=int(active[np.argmin(margin[active]/norm[active])])
    radius=float(margin[j]/norm[j])
    direction=(1 if holding[j]>=0 else -1)*jac[:,j]/norm[j]
    tau=holding+jac.T@(radius*direction)
    return dict(status="bounded",radius_n=radius,joint_index=j,limiting_direction_base=direction.tolist(),
                torque_at_boundary_nm=tau.tolist())


def study():
    load=origin.prior.base.retime.policy.segments.load
    src=load(*origin.SOURCE)
    route,=(r for r in src["references"] if r["target_base_m"][0]==origin.ORIGIN_M)
    reference,thin=origin.prior.arms()
    if origin.middle.digest(reference.model_dump(mode="json"))!=route["design_sha256"]:
        raise ValueError("Changed reference geometry")
    limits=src["protocol"]["ik"]["limits_nm"]
    rows=[]
    for name,trial in route["policies"].items():
        control,=(c for c in src["runs"] if c["record_id"]==route["record_id"] and c["shape"]=="50x70x2" and c["policy"]==name)
        if origin.middle.digest(trial)!=control["reference_sha256"] or origin.middle.digest(thin.model_dump(mode="json"))!=control["design_sha256"]:
            raise ValueError("Changed reference or design")
        for wall in (2,3):
            arm=thin if wall==2 else origin.prior.dyn.arch.wall.section_arm(reference,(50,70,3))
            samples=[]
            for r in trial["rows"]:
                q=r["retained_q_rad"]
                result=ball(position_jacobian(arm,q),gravity_torques(arm,q,2700.),limits) if r["passes"] else dict(status="rejected_knot",radius_n=None)
                samples.append(dict(knot=r["sample"],q_rad=q,**result))
            rows.append(dict(policy=name,wall_mm=wall,design_sha256=origin.middle.digest(arm.model_dump(mode="json")),
                             reference_sha256=control["reference_sha256"],samples=samples))
    return dict(schema="daedalus.arch_force_ball.v1",source_sha256=origin.SOURCE[1],origin_m=origin.ORIGIN_M,
                task_id=route["task_id"],split=route["split"],teacher_sha256=src["teacher_sha256"],
                checkpoint_sha256=src["checkpoint_sha256"],limits_nm=limits,
                joint_names=[j.name for j in thin.actuated_joints()],cases=rows,
                scope="Rigid, static base-frame force at TCP, zero applied couple and zero payload. Ideal joint output "
                      "clamps only; no gripper contact, structural allowable, duty rating or between-knot bound.")


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
