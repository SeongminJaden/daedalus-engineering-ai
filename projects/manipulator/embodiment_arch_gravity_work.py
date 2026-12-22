"""Integrate modeled gravity-compensation torque along archived geometric joint paths."""
import json
import numpy as np
from physics.dynamics.equations import gravity_torques
from physics.dynamics.forward import potential_energy_j
from . import embodiment_arch_origin_wall as origin

DENSITY = 2700.


def segment(arm,start,end):
    a,b=np.asarray(start,dtype=float),np.asarray(end,dtype=float)
    if a.shape!=(arm.dof,) or b.shape!=a.shape or not np.isfinite([a,b]).all():
        raise ValueError("Expected finite joint vectors of the arm's dimension")
    travel=b-a
    def integral(order):
        nodes,weights=np.polynomial.legendre.leggauss(order)
        torques=np.array([gravity_torques(arm,a+.5*(1+x)*travel,DENSITY) for x in nodes])
        return .5*(weights@torques)*travel
    coarse,fine=integral(8),integral(16)
    potential=potential_energy_j(arm,b,DENSITY)-potential_energy_j(arm,a,DENSITY)
    residual=float(fine.sum())-potential
    difference=float(max(abs(coarse-fine)))
    if max(abs(residual),difference)>1e-10:
        raise ValueError("Gravity work failed energy or quadrature check")
    return dict(joint_work_j=fine.tolist(),potential_change_j=potential,closure_error_j=residual,
                quadrature_change_j=difference)


def study():
    load=origin.prior.base.retime.policy.segments.load
    src=load(*origin.SOURCE)
    route,=(r for r in src["references"] if r["target_base_m"][0]==origin.ORIGIN_M)
    ref,thin=origin.prior.arms()
    if origin.middle.digest(ref.model_dump(mode="json"))!=route["design_sha256"]:
        raise ValueError("Reference design mismatch")
    rows=[]
    for name in ("teacher","clone"):
        control,=(c for c in src["runs"] if c["record_id"]==route["record_id"] and c["policy"]==name and c["shape"]=="50x70x2")
        trial=route["policies"][name]
        if origin.middle.digest(trial)!=control["reference_sha256"] or control["design_sha256"]!=origin.middle.digest(thin.model_dump(mode="json")):
            raise ValueError("Mismatched control or joint reference")
        knots=[r["retained_q_rad"] for r in trial["rows"]]
        for wall in (2,3):
            arm=thin if wall==2 else origin.prior.dyn.arch.wall.section_arm(ref,(50,70,3))
            segments=[segment(arm,a,b) for a,b in zip(knots,knots[1:])] if trial["all_pass"] else None
            rows.append(dict(policy=name,wall_mm=wall,design_sha256=origin.middle.digest(arm.model_dump(mode="json")),
                             reference_sha256=control["reference_sha256"],segments=segments,
                             net_potential_change_j=sum(r["potential_change_j"] for r in segments) if segments else None))
    return dict(schema="daedalus.arch_gravity_work.v1",source_sha256=origin.SOURCE[1],split=route["split"],
                task_id=route["task_id"],record_id=route["record_id"],origin_m=origin.ORIGIN_M,
                teacher_sha256=src["teacher_sha256"],checkpoint_sha256=src["checkpoint_sha256"],
                density_kg_m3=DENSITY,payload_kg=0,joint_names=[j.name for j in ref.actuated_joints()],cases=rows,
                scope="Signed actuator work against gravity on the prescribed straight joint-space segments of the quintics. "
                      "First accepted knot to last; excludes approach, tracking, inertia, dissipation and electrical consumption.")


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
