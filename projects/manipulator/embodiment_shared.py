"""Loaded posture holds after independent position IK for the same base-frame target."""
import json
import math

from core.assembly import forward_kinematics,inverse_kinematics
from .embodiment_forward import SEED,frozen_arms,hold
from .embodiment_reserved import FROZEN_SHA256


def study():
    target = [.46,.20,.04]
    cases = []
    for role,choice,arm in frozen_arms():
        ik = inverse_kinematics(arm,target,q0=SEED,tolerance_m=1e-7,max_iterations=200)
        origin = forward_kinematics(arm,ik.q).tool_position().tolist()
        error = math.dist(origin,target)
        if error>1e-7 or not arm.within_limits(ik.q,tol=0.):
            raise ValueError(f"Shared target unresolved for {role}")
        for shoulder in (10.,2.):
            run = hold(arm,[10.,shoulder,10.,10.,10.,10.],.0025,40,.5,(.04,.02,0.),
                       initial_q=ik.q,path_target=target)
            path = run["path"]
            errors = [error]+[r["target_error_m"] for r in path]
            cases.append(dict(role=role,design_sha256=choice["design_sha256"],ik_q_rad=ik.q.tolist(),
                initial_tool_position_m=origin,initial_error_m=error,initial_tool_speed_m_s=0.,
                peak_sampled_error_m=max(errors),rms_sampled_error_m=math.sqrt(sum(x*x for x in errors)/len(errors)),
                peak_sampled_tool_speed_m_s=max(r["tool_speed_m_s"] for r in path),hold=run))
    return dict(schema="daedalus.shared_position_hold.v1",selection_sha256=FROZEN_SHA256,target_base_m=target,
                ik_seed_q_rad=list(SEED),ik_tolerance_m=1e-7,ik_max_iterations=200,dt_s=.0025,steps=40,
                joint_names=[j.name for j in arm.actuated_joints()],payload_kg=.5,payload_com_tool_m=[.04,.02,0.],
                posture_control="computed torque, fixed IK joint positions",density_kg_m3=2700.,cases=cases)


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
