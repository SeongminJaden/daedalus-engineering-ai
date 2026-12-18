"""Isolate the elbow torque cap while holding the loaded shoulder cap fixed."""
import json

from core.assembly import forward_kinematics
from .embodiment_forward import SEED, frozen_arms, hold
from .embodiment_reserved import FROZEN_SHA256


def study():
    rows = []
    for role,choice,arm in frozen_arms():
        origin = forward_kinematics(arm,SEED).tool_position().tolist()
        for dt,steps in ((.005,20),(.0025,40),(.00125,80)):
            for elbow in (8.,10.,20.):
                result = hold(arm,[10.,2.,elbow,10.,10.,10.],dt,steps,.5,(.04,.02,0.),trace_joint=2)
                trace = result["joint_trace"]
                first = next((r for r in trace if r["saturated"]),None)
                previous = trace[first["step"]-1] if first and first["step"] else None
                rows.append(dict(role=role,design_sha256=choice["design_sha256"],initial_tool_position_m=origin,
                    dt_s=dt,requested_steps=steps,elapsed_s=result["elapsed_s"],output_limits_nm=result["output_limits_nm"],
                    elbow_first_saturated=first,elbow_preceding_sample=previous,
                    elbow_peak_abs_request_nm=max(abs(r["requested_nm"]) for r in trace),
                    saturated_steps_by_joint=result["saturated_steps_by_joint"],within_sampled_joint_limits=result["within_sampled_joint_limits"],
                    final_tool_drift_m=result["final_tool_position_error_m"]))
    return dict(schema="daedalus.elbow_saturation.v1",selection_sha256=FROZEN_SHA256,duration_s=.1,
                payload_kg=.5,payload_com_tool_m=[.04,.02,0.],initial_q_rad=list(SEED),
                command="computed_torque_fixed_posture",integrator="semi_implicit_euler",
                joint_names=[j.name for j in arm.actuated_joints()],cases=rows)


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
