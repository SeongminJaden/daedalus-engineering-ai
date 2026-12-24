"""Check the two archived short-arm half-second margins by refining only the plant step."""
import argparse
import hashlib
import json
import math
from pathlib import Path

import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_design_support_duration as duration

SOURCE_SHA = "9f419030a7027257d89fb2c95b50d40ad18041d0ac14dc0289492474f96ad980"
parent = duration.parent
servo = duration.servo


def replay(arm, seed, goal, control, hz=512):
    refs = control["trace"]
    if (hz not in (256,512) or [s["time_s"] for s in refs] != [i/32 for i in range(17)]
            or seed != refs[0]["q_rad"] or refs[0]["qd_rad_s"] != [0.]*6):
        raise ValueError("Incompatible start or clock")
    q, v = np.array(seed), np.zeros(6)
    trace = []
    stop = None
    clips = 0
    for i, ref in enumerate(refs):
        error = math.dist(forward_kinematics(arm,q).tool_position(),goal)
        row = dict(time_s=i/32,q_rad=q.tolist(),qd_rad_s=v.tolist(),command=None,task_error_m=error)
        trace.append(row)
        if i==16:
            break
        acceleration = (np.array(ref["reference_qdd_rad_s2"])+servo.KP*(ref["reference_q_rad"]-q)
                        +servo.KD*(ref["reference_qd_rad_s"]-v))
        requested = servo.requested_torque(arm,q,v,acceleration)
        if not np.isfinite(requested).all():
            stop = dict(reason="nonfinite_command",tick=i,substep=0)
            break
        applied = np.clip(requested,-parent.CAP_NM,parent.CAP_NM)
        saturated = np.flatnonzero(requested!=applied).tolist()
        clips += bool(saturated)
        row["command"] = dict(applied_nm=applied.tolist(),requested_nm=requested.tolist(),clipped_joints=saturated)
        for j in range(hz//32):
            q,v=servo.midpoint_step(arm,q,v,applied,1/hz)
            if not np.isfinite([q,v]).all() or not arm.within_limits(q,tol=0.):
                stop = dict(reason="nonfinite_or_joint_travel",tick=i,substep=j+1)
                break
        if stop:
            break
    return dict(cap_nm=parent.CAP_NM,stop=stop,completed=stop is None,trace=trace,clipped_commands=clips,
                terminal_task_error_m=error if stop is None else None,goal_pass=error<=.001 if stop is None else None)


def metrics(beam,rigid):
    return dict(terminal_error_m=beam["terminal_error_m"],
                tracking_margin_m=.001-beam["terminal_error_m"] if rigid["completed"] else None,
                peak_stress_pa=beam["peaks"]["stress_pa"]["stress_pa"] if beam["peaks"]["stress_pa"] else None,
                peak_displacement_m=beam["peaks"]["displacement_m"]["displacement_m"] if beam["peaks"]["displacement_m"] else None,
                peak_applied_nm=max((abs(a) for s in rigid["trace"] if s["command"]
                                     for a in s["command"]["applied_nm"]),default=None),
                clipped_updates=rigid["clipped_commands"])


def study(path):
    raw=Path(path).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=SOURCE_SHA:
        raise ValueError("Unexpected duration report")
    src=json.loads(raw)
    protocol=src["protocol"]
    factory=parent.source.panel.prior
    arm=factory._changed_forearm_length(factory.build_arm(),-.02)
    design_sha=factory._digest(arm.model_dump(mode="json"))
    results=[]
    for row in src["rows"]:
        if row["design"]!="short" or row["method"]!="adapted" or tuple(row["goal_m"]) not in duration.REQUIRED_GOALS:
            continue
        if row["design_sha256"]!=design_sha:
            raise ValueError("Design mismatch")
        control=row["achieved_500ms"]
        rigid=replay(arm,protocol["seed_q_rad"],row["goal_m"],control["rigid"])
        beam=parent.beam.evaluate(arm,rigid,protocol["stress_limit_pa"],protocol["tip_displacement_limit_m"])
        a,b=metrics(control["beam"],control["rigid"]),metrics(beam,rigid)
        results.append(dict(goal_m=row["goal_m"],request_sha256=row["request_sha256"],model_sha256=row["model_sha256"],
                            control_sha256=factory._digest(control),coarse=a,fine=b,
                            fine_minus_coarse={k:b[k]-a[k] if b[k] is not None else None for k in a},
                            status_256hz=control["beam"]["status"],status_512hz=beam["status"],rigid=rigid,beam=beam))
    if [tuple(r["goal_m"]) for r in results]!=list(duration.REQUIRED_GOALS):
        raise ValueError("Missing required goal")
    return dict(schema="daedalus.short_duration_refinement.v1",source_sha256=SOURCE_SHA,
                design_sha256=design_sha,original_protocol=protocol,refined_hz=512,results=results,
                other_designs_at_512hz={"nominal":"untested","long":"untested"},
                short_adapted_pass_both=all(r["status_512hz"]=="pass" for r in results))


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("duration_report")
    print(json.dumps(study(parser.parse_args().duration_report),sort_keys=True,indent=2,allow_nan=False))
