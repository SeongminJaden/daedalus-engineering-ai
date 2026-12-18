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


def replay(arm, design, subdivisions, shoulder):
    positions = np.array([row["q_rad"] for row in design["waypoints"]])
    times = np.linspace(0., 2., len(positions))
    steps = (len(times)-1)*subdivisions
    dt = 2./steps
    reference = waypoints(TARGETS[0], TARGETS[1], steps)
    commands = [(q,v,a) for i,j,q,v,a in segment_samples(positions,times,subdivisions)
                if j < subdivisions or i == len(times)-2]
    q, v = positions[0].copy(), np.zeros(6)
    limits = np.array([10.,shoulder,10.,10.,10.,10.])
    counts = np.zeros(6, dtype=int)
    peak_requested = np.zeros(6)
    first_clip = [None]*6
    history = [errors(arm, q, positions[0], reference[0])]
    status = "completed"
    stopped_joints = []
    for i,(goal,goal_v,goal_a) in enumerate(commands[:-1]):
        extra_m, g, c = point_terms(arm,q,v,.5,COM)
        inertia = mass_matrix(arm,q,2700.) + extra_m
        bias = inverse_dynamics(arm,q,v,np.zeros(6),2700.) + g + c
        requested = inertia @ (goal_a + 36*(goal-q) + 12*(goal_v-v)) + bias
        applied = np.clip(requested,-limits,limits)
        clipped = requested != applied
        for axis in np.flatnonzero(clipped & (counts==0)):
            first_clip[axis] = i*dt
        counts += clipped
        peak_requested = np.maximum(peak_requested, np.abs(requested))
        accel = np.linalg.solve(inertia, applied-bias)
        q += dt*v + .5*dt**2*accel
        v += dt*accel
        history.append(errors(arm,q,commands[i+1][0],reference[i+1]))
        if not arm.within_limits(q,tol=0.):
            status = "sampled_joint_travel_violation"
            stopped_joints = [j.name for j,val in zip(arm.actuated_joints(),q) if not j.within_limits(val,tol=0.)]
            break
    metrics = {}
    for name in history[0]:
        data = np.array([row[name] for row in history])
        metrics[name] = dict(peak_position_m=float(data[:,0].max()), rms_position_m=float(np.mean(data[:,0]**2)**.5),
                             peak_orientation_rad=float(data[:,1].max()), final_position_m=float(data[-1,0]))
    return dict(dt_s=dt, limits_nm=limits.tolist(), status=status, stop_joints=stopped_joints,
                scheduled_steps=steps, evaluated_steps=len(history)-1, elapsed_s=(len(history)-1)*dt,
                first_clip_s=first_clip, clip_steps=counts.tolist(), peak_requested_nm=peak_requested.tolist(),
                final_q_rad=q.tolist(), final_qd_rad_s=v.tolist(), errors=metrics)


def study():
    raw = (ROOT/"embodiment-path-v1.json").read_bytes()
    if hashlib.sha256(raw).hexdigest()!=PATH_SHA256:
        raise ValueError("Frozen path digest mismatch")
    path = next(p for p in json.loads(raw)["paths"] if p["path_id"]=="forward_to_offset")
    cases = []
    for role,choice,arm in frozen_arms():
        design = next(d for d in path["designs"] if d["role"]==role)
        if design["design_sha256"]!=choice["design_sha256"] or not any(
            s["duration_s"]==2. and s["status"]=="pass" for s in design["schedules"]):
            raise ValueError("Expected passing 2 s path for the frozen design")
        cases.append(dict(role=role,design_sha256=choice["design_sha256"],
                          runs=[replay(arm,design,n,limit) for n in (8,16) for limit in (10.,2.)]))
    return dict(schema="daedalus.path_replay.v1", path_sha256=PATH_SHA256, path_id=path["path_id"],
                payload_kg=.5, payload_center_tool_m=COM, density_kg_m3=2700., duration_s=2., kp_s_inv2=36., kd_s_inv=12.,
                model="Matched rigid plant and controller, ideal output torque clipping, no contact or friction.",
                integration="Constant acceleration from step start, right-sided command acceleration at knots.",
                metrics="Sampled errors from time zero through completion or first sampled travel violation.",
                cases=cases)


if __name__ == "__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
