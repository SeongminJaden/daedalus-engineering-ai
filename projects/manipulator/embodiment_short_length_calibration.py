"""Compare nominal-model IK and feedback to geometry-aware controls on the actual length variants."""
import argparse
import json
import math

import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_short_length_schedule as schedule

SHA = "75279e83c7bb136b3ccda658683a7bca6123746f024caeb50c61109569a7ef67"
lengths = schedule.lengths


def replay(plant, controller, seed, endpoint, goal):
    q0,q1 = np.array(seed),np.array(endpoint)
    q,v = q0.copy(),np.zeros_like(q0)
    trace,stop,clips = [],None,0
    for tick in range(21):
        ref,speed,acc = schedule.parent.beam.tracking.prior.state(q0,q1,tick/20,.625)
        error = math.dist(forward_kinematics(plant,q).tool_position(),goal)
        row = dict(time_s=tick/32,q_rad=q.tolist(),qd_rad_s=v.tolist(),reference_q_rad=ref.tolist(),
                   task_error_m=error,command=None)
        trace.append(row)
        if tick==20:
            break
        desired = acc+schedule.servo.KP*(ref-q)+schedule.servo.KD*(speed-v)
        requested = schedule.servo.requested_torque(controller,q,v,desired)
        if not np.isfinite(requested).all():
            stop=dict(tick=tick,substep=0,reason="nonfinite_command")
            break
        applied = np.clip(requested,-4.,4.)
        saturated = np.flatnonzero(requested!=applied).tolist()
        clips += bool(saturated)
        row["command"]=dict(applied_nm=applied.tolist(),requested_nm=requested.tolist(),clipped_joints=saturated)
        for substep in range(1,9):
            q,v=schedule.servo.midpoint_step(plant,q,v,applied,1/256)
            if not np.isfinite([q,v]).all() or not plant.within_limits(q,tol=0.):
                stop=dict(tick=tick,substep=substep,reason="nonfinite_or_joint_travel")
                break
        if stop:
            break
    return dict(cap_nm=4.,stop=stop,completed=stop is None,trace=trace,clipped_commands=clips,
                terminal_task_error_m=error if stop is None else None,goal_pass=error<=.001 if stop is None else None)


def study(schedule_path,length_path):
    prior=lengths.factorial.load(schedule_path,SHA)
    geometry=lengths.factorial.load(length_path,schedule.SOURCE_SHA)
    factory=lengths.source.panel.prior
    nominal=factory._changed_forearm_length(factory.build_arm(),-.02)
    model_sha=factory._digest(nominal.model_dump(mode="json"))
    if prior["source_sha256"]!=schedule.SOURCE_SHA or model_sha!=prior["policy_training_design_sha256"]:
        raise ValueError("Different model or parent")
    seed=geometry["seed_q_rad"]
    controls={(r["offset_m"],r["index"]):r for r in prior["rows"]}
    rows=[]
    for g in geometry["rows"]:
        offset=g["offset_m"]
        plant=lengths.candidate(nominal,offset)
        plant_sha=factory._digest(plant.model_dump(mode="json"))
        observed=forward_kinematics(plant,seed).tool_position().tolist()
        for c in g["cases"]:
            old=controls[offset,c["index"]]
            goal=c["goal_m"]
            request=lengths.source.gate.adapter.make_request(observed,goal)
            if (request!=c["request"] or request["request_sha256"]!=old["request_sha256"] or
                    old["gate"]!=c["gate"] or old["design_sha256"]!=plant_sha):
                raise ValueError("Unpaired policy observation, command or plant")
            command=c["gate"]["command_m"]
            ctrl=old["run_625ms"]
            result=ik=None
            status="abstained"
            if command is not None:
                ik=factory.retarget(nominal,seed,command,goal)
                status="ik_unavailable"
                if ik["status"]=="converged" and ik["within_limits"]:
                    if offset==0:
                        if plant_sha!=model_sha or ik!=c["assessment"]["ik"] or ik["q_rad"]!=ctrl["rigid"]["trace"][-1]["reference_q_rad"]:
                            raise ValueError("Nominal parity failure")
                        result=ctrl
                    else:
                        rigid=replay(plant,nominal,seed,ik["q_rad"],goal)
                        beam=schedule.parent.beam.evaluate(plant,rigid,prior["protocol"]["stress_limit_pa"],
                                                          prior["protocol"]["tip_displacement_limit_m"])
                        result=dict(rigid=rigid,beam=beam)
                    status=result["beam"]["status"]
            rows.append(dict(offset_m=offset,index=c["index"],goal_m=goal,request=request,gate=c["gate"],
                             actual_design_sha256=plant_sha,nominal_ik=ik,matched_status=old["status_625ms"],
                             control_sha256=factory._digest(ctrl) if ctrl else None,
                             matched_error_m=ctrl["rigid"]["terminal_task_error_m"] if ctrl else None,
                             nominal_control_reused=offset==0,mismatch_status=status,result=result))
    return dict(schema="daedalus.short_length_calibration.v1",schedule_sha256=SHA,length_sha256=schedule.SOURCE_SHA,
                frozen_policy_sha256=prior["model_sha256"],ik_controller_design_sha256=model_sha,protocol=prior["protocol"],
                duration_s=.625,rows=rows,all_cases_pass=all(r["mismatch_status"]=="pass" for r in rows))


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("schedule_report")
    parser.add_argument("length_report")
    args=parser.parse_args()
    print(json.dumps(study(args.schedule_report,args.length_report),sort_keys=True,indent=2,allow_nan=False))
