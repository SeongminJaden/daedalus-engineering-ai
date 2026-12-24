"""Test a single 625 ms retiming against the archived 500 ms length-perturbation screen."""
import argparse
import json
import math
import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_short_length_transfer as lengths

duration = lengths.transfer.duration
parent, servo = duration.parent, duration.servo
SOURCE_SHA = "18adbc6e9d12328d7a7a7ddcc936626e45f9695ed68673e2fee7639ce3a8a8e0"


def replay(arm, seed, end, goal, updates):
    if updates not in (16,20):
        raise ValueError("Expected registered duration")
    q0, q1 = np.array(seed), np.array(end)
    q, v = q0.copy(), np.zeros_like(q0)
    trace = []
    stop = None
    clipped = 0
    for i in range(updates+1):
        ref, speed, acc = parent.beam.tracking.prior.state(q0,q1,i/updates,updates/32)
        error = math.dist(forward_kinematics(arm,q).tool_position(),goal)
        row = dict(time_s=i/32,q_rad=q.tolist(),qd_rad_s=v.tolist(),command=None,
                   reference_q_rad=ref.tolist(),reference_qd_rad_s=speed.tolist(),
                   reference_qdd_rad_s2=acc.tolist(),task_error_m=error)
        trace.append(row)
        if i == updates:
            break
        requested = servo.requested_torque(arm,q,v,acc+servo.KP*(ref-q)+servo.KD*(speed-v))
        if not np.isfinite(requested).all():
            stop = dict(tick=i,substep=0,reason="nonfinite_command")
            break
        applied = np.clip(requested,-parent.CAP_NM,parent.CAP_NM)
        saturated = np.flatnonzero(requested!=applied).tolist()
        clipped += bool(saturated)
        row["command"] = dict(applied_nm=applied.tolist(),requested_nm=requested.tolist(),clipped_joints=saturated)
        for substep in range(1,9):
            q,v = servo.midpoint_step(arm,q,v,applied,1/256)
            if not np.isfinite([q,v]).all() or not arm.within_limits(q,tol=0.):
                stop = dict(tick=i,substep=substep,reason="nonfinite_or_joint_travel")
                break
        if stop:
            break
    return dict(cap_nm=parent.CAP_NM,stop=stop,completed=stop is None,trace=trace,clipped_commands=clipped,
                terminal_task_error_m=error if stop is None else None,goal_pass=error<=.001 if stop is None else None)


def choose(rows):
    if [(r["offset_m"],r["index"]) for r in rows] != [
            (offset,i) for offset in lengths.OFFSETS_M for i in (0,1)]:
        raise ValueError("Incomplete or duplicate comparison roster")
    for ms in (500,625):
        if all(r[f"status_{ms}ms"]=="pass" for r in rows):
            return ms
    return None


def study(path):
    src=lengths.factorial.load(path,SOURCE_SHA)
    factory=lengths.source.panel.prior
    nominal=factory._changed_forearm_length(factory.build_arm(),-.02)
    seed=src["seed_q_rad"]
    protocol=src["protocol"]
    rows=[]
    for geometry in src["rows"]:
        offset=geometry["offset_m"]
        arm=lengths.candidate(nominal,offset)
        design_sha=factory._digest(arm.model_dump(mode="json"))
        if design_sha!=geometry["execution_design_sha256"]:
            raise ValueError("Execution geometry changed")
        for c in geometry["cases"]:
            old=c["assessment"]
            run=old["dynamic"]
            extended=None
            status=old["status"]
            if run is not None:
                trace=run["rigid"]["trace"]
                end=old["ik"]["q_rad"]
                if trace[0]["q_rad"]!=seed or trace[-1]["reference_q_rad"]!=end or c["gate"]["command_m"] is None:
                    raise ValueError("Archived command or joint endpoints differ")
                rigid=replay(arm,seed,end,c["goal_m"],20)
                beam=parent.beam.evaluate(arm,rigid,protocol["stress_limit_pa"],protocol["tip_displacement_limit_m"])
                status=beam["status"]
                extended=dict(rigid=rigid,beam=beam)
            rows.append(dict(offset_m=offset,design_sha256=design_sha,index=c["index"],goal_m=c["goal_m"],
                             request_sha256=c["request"]["request_sha256"],gate=c["gate"],
                             control_sha256=factory._digest(run) if run else None,
                             status_500ms=old["status"],status_625ms=status,
                             terminal_error_500ms_m=run["rigid"]["terminal_task_error_m"] if run else None,
                             run_625ms=extended))
    return dict(schema="daedalus.short_length_schedule.v1",source_sha256=SOURCE_SHA,
                model_sha256=src["model_sha256"],policy_training_design_sha256=src["policy_training_design_sha256"],
                protocol=protocol,trial_durations_s=[.5,.625],selected_ms=choose(rows),rows=rows)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("length_report")
    print(json.dumps(study(parser.parse_args().length_report),sort_keys=True,indent=2,allow_nan=False))
