"""Short fixed-posture control using a clipped computed-torque law and rigid forward dynamics."""
import argparse
from dataclasses import replace
import hashlib
import json
import math

import numpy as np

from core.assembly import forward_kinematics, gravity_vector, position_jacobian, transform_point
from physics.dynamics.equations import inverse_dynamics, mass_matrix
from physics.dynamics.forward import forward_dynamics
from .arm import build_arm,starting_sections
from .drive_mount_gravity import _payload_point_acceleration
from .embodiment_cartesian import SEED
from .embodiment_pilot import _digest
from .embodiment_reserved import FROZEN_SHA256
from .embodiment_tasks import ROOT
from .startup_torque import _changed_forearm_length


def point_terms(arm,q,qd,mass,com):
    """Return point mass matrix, holding torque, and velocity-dependent bias."""
    pose = forward_kinematics(arm,q)
    point = transform_point(pose.tool,com)
    jac = position_jacobian(arm,q,point_world=point)
    acceleration = _payload_point_acceleration(pose,[j.name for j in arm.actuated_joints()],
                                               point,qd,np.zeros(arm.dof))
    return mass*(jac.T@jac),jac.T@(-mass*gravity_vector()),jac.T@(mass*acceleration)


def hold(arm,limits,dt=.005,steps=20,payload_kg=0.,com=(0.,0.,0.),*,trace_joint=None,initial_q=SEED,path_target=None):
    if trace_joint is not None and not 0<=trace_joint<arm.dof:
        raise ValueError("Invalid traced joint")
    trace = []
    if not math.isfinite(payload_kg) or payload_kg<0 or len(com)!=3 or not all(math.isfinite(v) for v in com):
        raise ValueError("Supply a finite nonnegative point mass and three finite tool coordinates")
    if len(limits)!=6 or not all(math.isfinite(v) and v>0 for v in limits):
        raise ValueError("Supply six finite positive output torque limits")
    if not math.isfinite(dt) or not 0<dt<=.01 or type(steps)!=int or not 1<=steps<=200:
        raise ValueError("Use a positive step of at most 10 ms and 1 to 200 steps")
    goal = np.asarray(initial_q,dtype=float)
    if goal.shape!=(6,) or not np.isfinite(goal).all() or not arm.within_limits(goal,tol=0.):
        raise ValueError("Initial joint positions must be finite and within travel")
    if path_target is not None and (len(path_target)!=3 or not all(math.isfinite(v) for v in path_target)):
        raise ValueError("Target requires three finite coordinates")
    samples = []
    q,qd = goal.copy(),np.zeros(6)
    origin = forward_kinematics(arm,q).tool_position()
    clips = np.zeros(6,dtype=int)
    peak = np.zeros(6)
    within = True
    for i in range(steps):
        desired_qdd = 36*(goal-q)-12*qd
        if payload_kg:
            extra_mass,gravity,velocity = point_terms(arm,q,qd,payload_kg,com)
            inertia = mass_matrix(arm,q,2700.)+extra_mass
            bias = inverse_dynamics(arm,q,qd,np.zeros(6),2700.)+gravity+velocity
            request = inertia@desired_qdd+bias
        else:
            request = inverse_dynamics(arm,q,qd,desired_qdd,2700.)
        applied = np.clip(request,-np.asarray(limits),np.asarray(limits))
        if trace_joint is not None:
            trace.append(dict(step=i,time_s=i*dt,requested_nm=float(request[trace_joint]),applied_nm=float(applied[trace_joint]),
                              saturated=bool(request[trace_joint]!=applied[trace_joint])))
        clips += request!=applied
        peak = np.maximum(peak,abs(applied))
        qdd = np.linalg.solve(inertia,applied-bias) if payload_kg else forward_dynamics(arm,q,qd,applied,2700.)
        if i==0:
            first = dict(requested_nm=request.tolist(),applied_nm=applied.tolist(),qdd_rad_s2=qdd.tolist())
        qd += qdd*dt
        q += qd*dt
        within = bool(arm.within_limits(q,tol=0.))
        if path_target is not None:
            point = forward_kinematics(arm,q).tool_position()
            samples.append(dict(time_s=(i+1)*dt,tool_position_m=point.tolist(),target_error_m=math.dist(point,path_target),
                                tool_speed_m_s=float(np.linalg.norm(position_jacobian(arm,q)@qd)),qd_rad_s=qd.tolist(),
                                clipped_in_previous_step=(request!=applied).tolist()))
        if not within:
            break
    report = dict(output_limits_nm=list(limits),first_step=first,saturated_steps_by_joint=clips.tolist(),
                peak_abs_applied_nm=peak.tolist(),elapsed_s=(i+1)*dt,within_sampled_joint_limits=within,
                final_q_rad=q.tolist(),final_qd_rad_s=qd.tolist(),max_final_joint_error_rad=float(max(abs(goal-q))),
                final_tool_position_error_m=math.dist(origin,forward_kinematics(arm,q).tool_position()))
    if path_target is not None:
        report["path"] = samples
    if trace_joint is not None:
        report["joint_trace"] = trace
    return report


def frozen_arms():
    raw = (ROOT/"embodiment-selection-v1.json").read_bytes()
    if hashlib.sha256(raw).hexdigest()!=FROZEN_SHA256:
        raise ValueError("Frozen selection digest mismatch")
    frozen = json.loads(raw)
    for role in ("candidate","baseline"):
        choice = frozen[role]
        sections = starting_sections()
        sections["forearm"] = replace(sections["forearm"],wall_thickness_m=choice["wall_mm"]/1000)
        arm = _changed_forearm_length(build_arm(sections),choice["forearm_change_m"])
        if _digest(arm.model_dump(mode="json"))!=choice["design_sha256"]:
            raise ValueError("Frozen design hash mismatch")
        yield role,choice,arm


def study(dt=.005,steps=20,payload_kg=0.,com=(0.,0.,0.)):
    cases = []
    for role,choice,arm in frozen_arms():
        for label,shoulder in (("equilibrium",10.),("limited_shoulder",2.)):
            result = hold(arm,[10.,shoulder,10.,10.,10.,10.],dt,steps,payload_kg,com)
            cases.append(dict(role=role,design_sha256=choice["design_sha256"],condition=label,**result))
    report = dict(schema="daedalus.forward_hold.v1",selection_sha256=FROZEN_SHA256,dt_s=dt,requested_steps=steps,
                initial_q_rad=list(SEED),initial_qd_rad_s=[0.]*6,goal_q_rad=list(SEED),
                joint_names=[j.name for j in arm.actuated_joints()],kp_s_inv2=36.,kd_s_inv=12.,
                integrator="semi_implicit_euler",assumed_density_kg_m3=2700.,payload_kg=payload_kg,
                model="rigid links, ideal output torque saturation, no contact, friction, or motor dynamics",cases=cases)
    if payload_kg:
        report.update(payload_model="rigidly attached point mass",payload_com_tool_m=list(com))
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dt-s",type=float,default=.005)
    parser.add_argument("--steps",type=int,default=20)
    parser.add_argument("--payload-kg",type=float,default=0.)
    parser.add_argument("--payload-com-m",type=float,nargs=3,default=(0.,0.,0.))
    args = parser.parse_args()
    try:
        print(json.dumps(study(args.dt_s,args.steps,args.payload_kg,args.payload_com_m),indent=2,sort_keys=True,allow_nan=False))
    except ValueError as exc:
        parser.error(str(exc))


if __name__=="__main__":
    main()
