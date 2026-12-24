"""State-feedback tracking of the first long-anchor quintic under two simulated torque clamps."""
import argparse
import hashlib
import json
import math
from pathlib import Path

import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_behavior_clone_feedback as servo
from . import embodiment_clone_gain_quintic as prior

SOURCE_SHA = "84bfe4fe300e6b821dd59d11043b32e29b18ce05d37b891654401d9c44aacf8a"
CAPS = (4.,3.)
SUBSTEPS = 8


def replay(arm,motion,goal,cap):
    refs=motion["samples"]
    if (len(refs)!=9 or [s["time_s"] for s in refs]!=[i/32 for i in range(9)] or
            motion["seed_q_rad"]!=refs[0]["q_rad"] or refs[0]["qd_rad_s"]!=[0.]*6):
        raise ValueError("Unexpected archived start or clock")
    q=np.asarray(motion["seed_q_rad"])
    v=np.zeros_like(q)
    trace=[]
    stop=None
    for k,ref in enumerate(refs):
        xyz=forward_kinematics(arm,q).tool_position()
        ref_xyz=forward_kinematics(arm,ref["q_rad"]).tool_position()
        row=dict(tick=k,time_s=ref["time_s"],q_rad=q.tolist(),qd_rad_s=v.tolist(),tcp_m=xyz.tolist(),
                 task_error_m=math.dist(xyz,goal),reference_error_m=math.dist(xyz,ref_xyz),
                 reference_q_rad=ref["q_rad"],reference_qd_rad_s=ref["qd_rad_s"],
                 reference_qdd_rad_s2=ref["qdd_rad_s2"],command=None)
        trace.append(row)
        if k==len(refs)-1:
            break
        desired=np.asarray(ref["qdd_rad_s2"])+servo.KP*(ref["q_rad"]-q)+servo.KD*(ref["qd_rad_s"]-v)
        requested=servo.requested_torque(arm,q,v,desired)
        if not np.isfinite(requested).all():
            stop=dict(reason="nonfinite_command",tick=k,substep=0)
            break
        applied=np.clip(requested,-cap,cap)
        row["command"]=dict(requested_nm=requested.tolist(),applied_nm=applied.tolist(),
                            clipped_joints=np.flatnonzero(requested!=applied).tolist())
        for substep in range(1,SUBSTEPS+1):
            q,v=servo.midpoint_step(arm,q,v,applied,1/(32*SUBSTEPS))
            if not np.isfinite([q,v]).all() or not arm.within_limits(q,tol=0.):
                stop=dict(reason="nonfinite_or_joint_travel",tick=k,substep=substep)
                break
        if stop:
            break
    completed=stop is None and len(trace)==9
    final=trace[-1]["task_error_m"] if completed else None
    commands=[s["command"] for s in trace if s["command"] is not None]
    return dict(cap_nm=cap,stop=stop,completed=completed,trace=trace,command_count=len(commands),
                clipped_commands=sum(bool(c["clipped_joints"]) for c in commands),
                peak_requested_nm=max((max(map(abs,c["requested_nm"])) for c in commands),default=None),
                peak_applied_nm=max((max(map(abs,c["applied_nm"])) for c in commands),default=None),
                terminal_task_error_m=final,terminal_reference_error_m=trace[-1]["reference_error_m"] if completed else None,
                goal_pass=final<=.001 if completed else None)


def study(path):
    raw=Path(path).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=SOURCE_SHA:
        raise ValueError("Quintic report hash mismatch")
    parent=json.loads(raw)
    result=[]
    goal=None
    for option in parent["options"]:
        if (option["group"],option["anchor"])!=("support_informed","long"):
            continue
        name=option["design"]
        delta=dict(prior.static.source.stations.DESIGNS)[name]
        arm=prior.static.source.panel.prior._changed_forearm_length(prior.static.source.panel.prior.build_arm(),delta)
        if prior.static.source.panel.prior._digest(arm.model_dump(mode="json"))!=option["design_sha256"]:
            raise ValueError("Plant differs from prescribed arm")
        r=option["rows"][0]
        if goal is None:
            goal=r["goal_m"]
        if r["goal_m"]!=goal:
            raise ValueError("Different goal across paired conditions")
        motion=r["motion"]
        result.append(dict(design=name,design_sha256=option["design_sha256"],method=option["method"],
                           source_row_id=r["source_row_id"],request_sha256=r["request_sha256"],
                           source_status=r["source_status"],reference_sha256=prior.static.source.panel.prior._digest(motion) if motion else None,
                           prescribed_endpoint_error_m=motion["terminal_error_m"] if motion else None,
                           results=[replay(arm,motion,goal,c) for c in CAPS] if motion else None))
    return dict(schema="daedalus.clone_gain_quintic_tracking.v1",source_sha256=SOURCE_SHA,
                policy_sha256=parent["policy_source_sha256"],adapter_sha256=parent["adapter_sha256"],
                checkpoint_sha256=parent["checkpoint_sha256"],split=parent["split"],anchor="long",station=0,
                goal_m=goal,goal_tolerance_m=.001,caps_nm=CAPS,duration_s=.25,control_hz=32,plant_hz=256,
                kp=servo.KP,kd=servo.KD,density_kg_m3=2700.,payload_kg=0.,hardware_feasibility="unassessed",
                actual_structural_response=None,cases=result)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("quintic_report")
    print(json.dumps(study(parser.parse_args().quintic_report),sort_keys=True,indent=2,allow_nan=False))
