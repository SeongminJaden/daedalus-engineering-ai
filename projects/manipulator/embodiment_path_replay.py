"""Computed-torque tracking on the archived loaded two-second transfer."""
import hashlib
import json

import numpy as np
from scipy.spatial.transform import Rotation

from core.assembly import forward_kinematics
from physics.dynamics.equations import inverse_dynamics, mass_matrix
from .embodiment_path_load import COM, PATH_SHA256, ROOT, TARGETS, frozen_arms, point_terms, segment_samples, waypoints


def errors(arm, actual, command, reference):
    frames = [forward_kinematics(arm, q).tool for q in (actual, command)]
    target = np.eye(4)
    target[:3, :3], target[:3, 3] = reference["rotation_base"], reference["position_base_m"]
    result = {}
    for name, a, b in (("interpolation", frames[1], target), ("tracking", frames[0], frames[1]),
                       ("total", frames[0], target)):
        result[name] = [float(np.linalg.norm(a[:3,3]-b[:3,3])),
                        Rotation.from_matrix(a[:3,:3] @ b[:3,:3].T).magnitude()]
    return result


def rk4_step(q, v, h, initial_acceleration, acceleration):
    """Advance q'=v and v'=acceleration(q,v) under the supplied held input."""
    k1 = initial_acceleration
    v2 = v + h*k1/2
    k2 = acceleration(q + h*v/2, v2)
    v3 = v + h*k2/2
    k3 = acceleration(q + h*v2/2, v3)
    v4 = v + h*k3
    k4 = acceleration(q + h*v3, v4)
    return q + h*(v + 2*v2 + 2*v3 + v4)/6, v + h*(k1 + 2*k2 + 2*k3 + k4)/6


def replay(arm, design, subdivisions, shoulder, *, plant_substeps=None, integrator="constant_acceleration", observation_delay_updates=0, predictor=None, actual_payload_kg=.5, terminal_hold_updates=0, hold_model_payload_kg=None, hold_mass_estimator=None, initial_model_payload_kg=.5, early_payload_update=None):
    if early_payload_update is not None:
        intervals, early_estimator = early_payload_update
        if (type(intervals) is not int or intervals < 1 or not callable(early_estimator)
                or observation_delay_updates != 1 or plant_substeps is None
                or hold_model_payload_kg is not None):
            raise ValueError("Early estimation requires a single delayed, traced update after positive intervals")
    if type(terminal_hold_updates) is not int or terminal_hold_updates < 0:
        raise ValueError("Terminal hold updates must be a nonnegative integer")
    if hold_mass_estimator is not None and (not callable(hold_mass_estimator) or not terminal_hold_updates
            or observation_delay_updates != 1 or plant_substeps is None or hold_model_payload_kg is not None):
        raise ValueError("Hold mass estimation requires a traced delayed hold without an explicit mass update")
    if hold_model_payload_kg is not None and (not terminal_hold_updates or
            not np.isfinite(hold_model_payload_kg) or hold_model_payload_kg < 0):
        raise ValueError("Hold model payload requires a hold and finite nonnegative mass")
    if not np.isfinite(initial_model_payload_kg) or initial_model_payload_kg < 0:
        raise ValueError("Initial controller payload must be finite and nonnegative")
    if not np.isfinite(actual_payload_kg) or actual_payload_kg < 0:
        raise ValueError("Actual point payload mass must be finite and nonnegative")
    if type(observation_delay_updates) is not int or observation_delay_updates not in (0,1):
        raise ValueError("Observation delay must be zero or one controller update")
    if predictor is not None and (not callable(predictor) or observation_delay_updates != 1):
        raise ValueError("A callable predictor requires one delayed observation update")
    if integrator not in ("constant_acceleration", "rk4"):
        raise ValueError("Unsupported integration method")
    count = 1 if plant_substeps is None else plant_substeps
    if type(count) is not int or count < 1:
        raise ValueError("plant_substeps must be a positive integer")
    positions = np.array([row["q_rad"] for row in design["waypoints"]])
    times = np.linspace(0., 2., len(positions))
    steps = (len(times)-1)*subdivisions
    if early_payload_update is not None and hold_mass_estimator is not None and intervals+1 >= steps:
        raise ValueError("Early update must precede the hold estimator")
    dt = 2./steps
    reference = waypoints(TARGETS[0], TARGETS[1], steps*count)
    commands = [(q,v,a) for i,j,q,v,a in segment_samples(positions,times,subdivisions*count)
                if j < subdivisions*count or i == len(times)-2]
    if terminal_hold_updates:
        hold_command = (positions[-1],np.zeros(6),np.zeros(6))
        commands[-1:] = [hold_command]*(1+terminal_hold_updates*count)
        reference.extend([reference[-1]]*(terminal_hold_updates*count))
        steps += terminal_hold_updates
    q, v = positions[0].copy(), np.zeros(6)
    limits = np.array([10.,shoulder,10.,10.,10.,10.])
    counts = np.zeros(6, dtype=int)
    peak_requested = np.zeros(6)
    first_clip = [None]*6
    history = [errors(arm, q, positions[0], reference[0])]
    status = "completed"
    stopped_joints = []
    controller_payload = initial_model_payload_kg
    def model_terms(q, v, payload_kg=None):
        mass = controller_payload if payload_kg is None else payload_kg
        extra_m, g, c = point_terms(arm,q,v,mass,COM)
        return (mass_matrix(arm,q,2700.) + extra_m,
                inverse_dynamics(arm,q,v,np.zeros(6),2700.) + g + c)

    def plant_terms(q, v):
        return model_terms(q,v,actual_payload_kg)

    last_applied = None
    previous_observation = (-1,q.copy(),v.copy())
    trace = []
    plant_dt = dt/count
    plant_steps = 0
    for i in range(steps):
        if early_payload_update is not None and i == intervals+1:
            # Delayed boundary state at t=0 has no preceding applied command.
            evidence = [dict(start_s=0.,end_s=0.,q_rad=positions[0].tolist(),
                             qd_rad_s=np.zeros(arm.dof).tolist(),applied_nm=None)]
            fields = ("start_s","end_s","q_rad","qd_rad_s","applied_nm")
            evidence.extend({k:r[k] for k in fields} for r in trace[:-1])
            controller_payload = early_estimator(evidence)
            if not np.isfinite(controller_payload) or controller_payload < 0:
                raise ValueError("Invalid early payload estimate")
        if hold_model_payload_kg is not None and i == steps-terminal_hold_updates:
            controller_payload = hold_model_payload_kg
        if hold_mass_estimator is not None and i == steps-terminal_hold_updates:
            # At update i the latest observation is the end of interval i-2.
            controller_payload = hold_mass_estimator(trace[:-1])
            if not np.isfinite(controller_payload) or controller_payload < 0:
                raise ValueError("Invalid inferred payload mass")
        goal,goal_v,goal_a = commands[i*count]
        inertia, bias = plant_terms(q, v)
        if observation_delay_updates:
            observed_tick, sensed_q, sensed_v = previous_observation
            previous_observation = (i,q.copy(),v.copy())
            if predictor is not None and last_applied is not None:
                sensed_q, sensed_v = predictor(sensed_q,sensed_v,last_applied,dt,model_terms)
            controller_m, controller_bias = model_terms(sensed_q,sensed_v)
        else:
            observed_tick, sensed_q, sensed_v = i,q,v
            controller_m, controller_bias = (inertia,bias) if actual_payload_kg == controller_payload else model_terms(q,v)
        requested = controller_m @ (goal_a + 36*(goal-sensed_q) + 12*(goal_v-sensed_v)) + controller_bias
        applied = np.clip(requested,-limits,limits)
        if predictor is not None:
            last_applied = applied.copy()
        clipped = requested != applied
        for axis in np.flatnonzero(clipped & (counts==0)):
            first_clip[axis] = i*dt
        counts += clipped
        peak_requested = np.maximum(peak_requested, np.abs(requested))
        for substep in range(count):
            if substep:
                inertia, bias = plant_terms(q, v)
            accel = np.linalg.solve(inertia, applied-bias)
            if integrator == "rk4":
                def acceleration(stage_q, stage_v):
                    stage_m, stage_bias = plant_terms(stage_q, stage_v)
                    return np.linalg.solve(stage_m, applied-stage_bias)
                q, v = rk4_step(q, v, plant_dt, accel, acceleration)
            else:
                q += plant_dt*v + .5*plant_dt**2*accel
                v += plant_dt*accel
            plant_steps += 1
            if not arm.within_limits(q,tol=0.):
                status = "sampled_joint_travel_violation"
                stopped_joints = [j.name for j,val in zip(arm.actuated_joints(),q) if not j.within_limits(val,tol=0.)]
                break
        history.append(errors(arm,q,commands[plant_steps][0],reference[plant_steps]))
        if plant_substeps is not None:
            trace.append(dict(update=i, start_s=i*dt, end_s=plant_steps*plant_dt,
                              applied_nm=applied.tolist(), plant_steps=substep+1, q_rad=q.tolist()))
            if terminal_hold_updates or early_payload_update is not None:
                trace[-1]["qd_rad_s"] = v.tolist()
                trace[-1]["clipped"] = clipped.tolist()
            if observation_delay_updates:
                trace[-1]["observation_timestamp_s"] = observed_tick*dt
        if status != "completed":
            break
    metrics = {}
    for name in history[0]:
        data = np.array([row[name] for row in history])
        metrics[name] = dict(peak_position_m=float(data[:,0].max()), rms_position_m=float(np.mean(data[:,0]**2)**.5),
                             peak_orientation_rad=float(data[:,1].max()), final_position_m=float(data[-1,0]))
    report = dict(dt_s=dt, limits_nm=limits.tolist(), status=status, stop_joints=stopped_joints,
                scheduled_steps=steps, evaluated_steps=len(history)-1, elapsed_s=plant_steps*plant_dt,
                first_clip_s=first_clip, clip_steps=counts.tolist(), peak_requested_nm=peak_requested.tolist(),
                final_q_rad=q.tolist(), final_qd_rad_s=v.tolist(), errors=metrics)
    if plant_substeps is not None:
        report.update(plant_substeps_per_update=count, plant_dt_s=plant_dt, evaluated_plant_steps=plant_steps,
                      control_trace=trace)
    return report


def qualified_designs():
    raw = (ROOT/"embodiment-path-v1.json").read_bytes()
    if hashlib.sha256(raw).hexdigest()!=PATH_SHA256:
        raise ValueError("Frozen path digest mismatch")
    path = next(p for p in json.loads(raw)["paths"] if p["path_id"]=="forward_to_offset")
    for role,choice,arm in frozen_arms():
        design = next(d for d in path["designs"] if d["role"]==role)
        if design["design_sha256"]!=choice["design_sha256"] or not any(
            s["duration_s"]==2. and s["status"]=="pass" for s in design["schedules"]):
            raise ValueError("Expected passing 2 s path for the frozen design")
        yield role,choice,arm,design


def study():
    cases = []
    for role,choice,arm,design in qualified_designs():
        cases.append(dict(role=role,design_sha256=choice["design_sha256"],
                          runs=[replay(arm,design,n,limit) for n in (8,16) for limit in (10.,2.)]))
    return dict(schema="daedalus.path_replay.v1", path_sha256=PATH_SHA256, path_id="forward_to_offset",
                payload_kg=.5, payload_center_tool_m=COM, density_kg_m3=2700., duration_s=2., kp_s_inv2=36., kd_s_inv=12.,
                model="Matched rigid plant and controller, ideal output torque clipping, no contact or friction.",
                integration="Constant acceleration from step start, right-sided command acceleration at knots.",
                metrics="Sampled errors from time zero through completion or first sampled travel violation.",
                cases=cases)


if __name__ == "__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
