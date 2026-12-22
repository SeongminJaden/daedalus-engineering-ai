"""Concurrent shaft demand on the same timed teacher/clone reference for each wall."""
import json
import numpy as np
from physics.dynamics.equations import inverse_dynamics
from physics.dynamics.forward import potential_energy_j
from . import embodiment_arch_origin_wall as origin
from .motion_torque import _arm_shaft, _shaft_energy


def assess(arm,trial,dt):
    if not trial["all_pass"]:
        return dict(status="missing_reference",grids=None)
    knots=[np.asarray(s["retained_q_rad"]) for s in trial["rows"]]
    times,power=[],[]
    for i,(a,b) in enumerate(zip(knots,knots[1:])):
        for k in range(1 if i else 0,81):
            q,v,acc=origin.prior.base.retime.policy.segments.quintic(a,b,k/80,dt)
            tau=inverse_dynamics(arm,q,v,acc,2700.)
            times.append(dt*(i+k/80))
            power.append(tau*v)
    potential=potential_energy_j(arm,knots[-1],2700.)-potential_energy_j(arm,knots[0],2700.)
    grids=[]
    for stride in (2,1):
        t=np.asarray(times[::stride])
        p=np.asarray(power[::stride])
        joints=[_shaft_energy(t,column,column) for column in p.T]
        totals=_arm_shaft(t,p,t,p,joints)
        grids.append(dict(intervals_per_segment=80//stride,joints=joints,**totals,
                          net_work_minus_potential_j=totals["net_work_j"]-potential))
    return dict(status="assessed",grids=grids,endpoint_potential_change_j=potential)


def study():
    src=origin.prior.base.retime.policy.segments.load(*origin.SOURCE)
    route,=(r for r in src["references"] if r["target_base_m"][0]==origin.ORIGIN_M)
    ref,thin=origin.prior.arms()
    cases=[]
    for policy,trial in route["policies"].items():
        old,=(r for r in src["runs"] if r["record_id"]==route["record_id"] and r["policy"]==policy and r["shape"]=="50x70x2")
        if (origin.middle.digest(trial)!=old["reference_sha256"] or origin.middle.digest(thin.model_dump(mode="json"))!=old["design_sha256"]
                or origin.middle.digest(ref.model_dump(mode="json"))!=route["design_sha256"]):
            raise ValueError("Changed design or policy reference")
        for wall in (2,3):
            arm=thin if wall==2 else origin.prior.dyn.arch.wall.section_arm(ref,(50,70,3))
            cases.append(dict(policy=policy,wall_mm=wall,design_sha256=origin.middle.digest(arm.model_dump(mode="json")),
                reference_sha256=old["reference_sha256"],segment_s=old["segment_s"],**assess(arm,trial,old["segment_s"])))
    return dict(schema="daedalus.arch_shaft_power.v1",source_sha256=origin.SOURCE[1],task_id=route["task_id"],
                record_id=route["record_id"],split=route["split"],origin_m=origin.ORIGIN_M,teacher_sha256=src["teacher_sha256"],
                checkpoint_sha256=src["checkpoint_sha256"],joint_names=[j.name for j in thin.actuated_joints()],cases=cases,
                scope="Prescribed rest-to-rest quintics, zero payload, rigid inverse dynamics. Concurrent output-shaft power "
                      "sampled on nested grids. Braking is negative mechanical work; electrical draw, regeneration, "
                      "closed-loop tracking and continuous peak bounds remain unassessed.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
