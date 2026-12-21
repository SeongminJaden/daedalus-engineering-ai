"""Acceleration-space compensation at the stationary first ranked calibration stop."""
import json

import numpy as np
from core.assembly import gravity_vector, joint_torques, position_jacobian
from physics.dynamics.equations import mass_matrix
from . import embodiment_behavior_clone_ranked_hold as hold

SOURCE = ("embodiment-behavior-clone-ranked-hold-v1.json",
          "d394270da5de3aa5880e5381d6e365a047bb2781929b210394bd2a048f7718d8")


def study():
    fb,access = hold.fb,hold.access
    src=fb.dynamics.load(*SOURCE)
    prev=fb.dynamics.load(*hold.SOURCE)
    if src["source_sha256"] != hold.SOURCE[1] or prev["ranked_ticks"][:2] != [0,36]:
        raise ValueError("Target archive mismatch")
    q=np.array(prev["target_q_rad"])
    zero=np.zeros_like(q)
    mass=src["payload_kg"]
    cap=src["integral_acceleration_cap_rad_s2"]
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
            if fb.bc._digest(arm.model_dump(mode="json"))!=prev["cases"][key][name]:
                raise ValueError("Arm geometry changed")
        static=joint_torques(plant,q,density,tip_force_n=mass*gravity_vector())
        required=np.linalg.solve(inertia,static-bias)
        tau=command(required)
        actual_accel=access.loaded.payload.acceleration(plant,q,zero,tau,density,delta=delta,payload_kg=mass)
        torque_error=float(max(abs(static-tau)))
        if torque_error>1e-10 or max(abs(actual_accel))>1e-8:
            raise ValueError("Static equilibrium replay failed")
        recorded=np.array([cmd["integral_rad_s2"] for cmd in src["cases"][key]["commands"]])
        per_joint_caps=np.sum(abs(recorded)>=cap,axis=0)
        limited=np.clip(required,-cap,cap)
        cases[key]=dict(required_rad_s2=required.tolist(),integral_cap_headroom_rad_s2=(cap-abs(required)).tolist(),
            exceeding_joints=[j.name for j,v in zip(joints,required,strict=True) if abs(v)>cap],
            worst_joint=joints[int(np.argmax(abs(required)))].name,
            static_torque_nm=static.tolist(),torque_headroom_nm=10.-max(abs(tau)),
            forward_equilibrium_residual_rad_s2=max(abs(actual_accel)),inverse_torque_residual_nm=torque_error,
            component_clipped_static_torque_error_nm=(command(limited)-static).tolist(),
            recorded_integral_min_rad_s2=recorded.min(axis=0).tolist(),
            recorded_integral_max_rad_s2=recorded.max(axis=0).tolist(),recorded_last_rad_s2=recorded[-1].tolist(),
            last_minus_required_rad_s2=(recorded[-1]-required).tolist(),recorded_capped_updates_by_joint=per_joint_caps.tolist())
    return fb.bc.seal(dict(schema="daedalus.bc_static_compensation.v1",hold_archive_sha256=SOURCE[1],
        target_archive_sha256=hold.SOURCE[1],target_q_rad=q.tolist(),minimum_travel_margin_rad=travel,
        joint_names=[j.name for j in joints],controller_wall_mm=2.5,payload_kg=mass,
        torque_limit_nm=10.,per_axis_integral_cap_rad_s2=cap,controller_static_torque_nm=bias.tolist(),
        inertia_verification_error_kg_m2=float(np.max(abs(inertia-columns))),cases=cases,
        scope="Target equilibrium with zero position error, velocity and desired acceleration. "
              "The full coupled midpoint-controller inertia maps an additive integral term to torque. "
              "Recorded integrals are from evolving hold states. Component clipping is a diagnostic; "
              "it does not minimize torque error or predict performance after a gain or cap change."))


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
