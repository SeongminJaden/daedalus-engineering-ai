"""Acceleration-space compensation at the stationary second ranked calibration stop."""
import json

import numpy as np
from core.assembly import gravity_vector, joint_torques, position_jacobian
from physics.dynamics.equations import mass_matrix
from . import embodiment_behavior_clone_ranked_second_hold as second

hold = second.hold

SOURCE = ("embodiment-behavior-clone-ranked-second-hold-v1.json",
          "fc57da5861da43d033384a8f107c4a105a33e9da490cf55beebd39105e4bbb69")


def study():
    fb,access = hold.fb,hold.access
    src=fb.dynamics.load(*SOURCE)
    prev=fb.dynamics.load(*second.SOURCE)
    geometry=fb.dynamics.load(*hold.SOURCE)
    settings=fb.dynamics.load(*second.leg.extension.SOURCE)
    if (src["source_sha256"] != second.SOURCE[1] or prev["reference_ticks"] != [36,72]
            or src["controller_source_sha256"] != second.leg.extension.SOURCE[1]):
        raise ValueError("Changed tick-72 experiment")
    q=np.array(prev["target_q_rad"])
    zero=np.zeros_like(q)
    mass=prev["payload_kg"]
    cap=np.array(settings["caps_rad_s2"])
    original=access.loaded.model.source.matched.inputs()[-2]
    controller=access.tare.beam.section_arm(original,(50,70,2.5))
    density=access.loaded.model.source.DENSITY
    delta=access.loaded.model.yaw_delta(controller.link("base_column"),density)
    jac=position_jacobian(controller,q)
    inertia=mass_matrix(controller,q,density)+mass*jac.T@jac
    inertia[0,0]+=delta
    def command(a):
        return access.loaded.payload.torque(controller,q,zero,a,None,delta=delta,payload_kg=mass)
    bias=command(zero)
    columns=np.column_stack([command(axis)-bias for axis in np.eye(len(q))])
    if not np.allclose(inertia,columns,rtol=0,atol=1e-12):
        raise ValueError("Independent controller torque map mismatch")
    joints=controller.actuated_joints()
    travel=float(min(min(x-j.lower_limit,j.upper_limit-x) for x,j in zip(q,joints,strict=True)))
    cases={}
    for wall in (2,3):
        key=f"{wall}mm"
        plant=access.tare.beam.section_arm(original,(50,70,wall))
        for arm,name in ((plant,"plant_sha256"),(controller,"controller_sha256")):
            if fb.bc._digest(arm.model_dump(mode="json"))!=geometry["cases"][key][name]:
                raise ValueError("Arm geometry changed")
        static=joint_torques(plant,q,density,tip_force_n=mass*gravity_vector())
        required=np.linalg.solve(inertia,static-bias)
        tau=command(required)
        actual_accel=access.loaded.payload.acceleration(plant,q,zero,tau,density,delta=delta,payload_kg=mass)
        torque_error=float(max(abs(static-tau)))
        if torque_error>1e-10 or max(abs(actual_accel))>1e-8:
            raise ValueError("Static equilibrium replay failed")
        recorded=np.array([cmd["integral_rad_s2"] for cmd in src["cases"][key]["commands"]])
        row=src["cases"][key]
        if (recorded[-1].tolist()!=row["final_integral_rad_s2"] or row["initial_state"]["q_rad"]!=prev["cases"][key]["arrival"]["q_rad"]
                or row["status"]!="budget_exhausted" or row["release_eligible"]):
            raise ValueError("Archived hold or handoff changed")
        per_joint_caps=np.sum(abs(recorded)>=cap,axis=0)
        limited=np.clip(required,-cap,cap)
        cases[key]=dict(prior_status=row["status"],prior_end_ticks=row["first_end_ticks"],
            applied_final_integral_at_target_minus_static_nm=(command(recorded[-1])-static).tolist(),
            required_rad_s2=required.tolist(),integral_cap_headroom_rad_s2=(cap-abs(required)).tolist(),
            exceeding_joints=[j.name for j,v,c in zip(joints,required,cap,strict=True) if abs(v)>c],
            worst_joint=joints[int(np.argmax(abs(required)))].name,
            static_torque_nm=static.tolist(),torque_headroom_nm=10.-max(abs(tau)),
            forward_equilibrium_residual_rad_s2=max(abs(actual_accel)),inverse_torque_residual_nm=torque_error,
            component_clipped_static_torque_error_nm=(command(limited)-static).tolist(),
            recorded_integral_min_rad_s2=recorded.min(axis=0).tolist(),
            recorded_integral_max_rad_s2=recorded.max(axis=0).tolist(),recorded_last_rad_s2=recorded[-1].tolist(),
            last_minus_required_rad_s2=(recorded[-1]-required).tolist(),recorded_capped_updates_by_joint=per_joint_caps.tolist())
    return fb.bc.seal(dict(schema="daedalus.bc_second_compensation.v1", reference_tick=72,hold_archive_sha256=SOURCE[1],
        target_archive_sha256=second.SOURCE[1],settings_archive_sha256=second.leg.extension.SOURCE[1],target_q_rad=q.tolist(),minimum_travel_margin_rad=travel,
        joint_names=[j.name for j in joints],controller_wall_mm=2.5,payload_kg=mass,
        torque_limit_nm=10.,per_axis_integral_cap_rad_s2=cap.tolist(),controller_static_torque_nm=bias.tolist(),
        inertia_verification_error_kg_m2=float(np.max(abs(inertia-columns))),cases=cases,
        scope="Target equilibrium with zero position error, velocity and desired acceleration. "
              "The full coupled midpoint-controller inertia maps an additive integral term to torque. "
              "Recorded integrals are from evolving hold states. Component clipping is a diagnostic; "
              "it does not minimize torque error or predict performance after a gain or cap change."))


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
