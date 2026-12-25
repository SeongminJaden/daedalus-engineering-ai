"""Commission the compensated AK80 short arm before querying the fixed opposite-side fiducial."""
import json
import math

import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_lateral_rotor_transfer as transfer

source = transfer.source
loaded = transfer.loaded
PINS = {
    "embodiment-arch-commissioning-dynamics-v1.json":"1ecf80d5b7a9a1b46adbb4624447699d0af74cb783db78922d918086fb0bad5c",
    "embodiment-arch-settled-handoff-v1.json":"20a6abc2b3a56a9b7f97b9b50a7c777fa7efc4b88ff404cbed4e33fb3fe1018c",
    "embodiment-lateral-rotor-transfer-v1.json":"a12e073fdb0d60b8657ae9a7e35766ffe6561d1df5028b95a9fc842375236e59",
}
MOTION_GATES = ("completed","unclipped","stock","stress_pa","displacement_m")
STATE = ("q_rad","qd_rad_s","reference_q_rad")


def phase(arm, measure, state, target, goal, ticks, inertia, protocol):
    limits = protocol["limits"]
    shoulder, = [i for i,j in enumerate(arm.actuated_joints()) if j.name == "j2_shoulder"]
    elbow, = [i for i,j in enumerate(arm.actuated_joints()) if j.child == "forearm"]
    solve = transfer.prior.plant(shoulder,inertia)
    beam = loaded.replay.SCHEDULE.parent.beam.beam
    section = beam.section(arm)
    knots = [state["reference_q_rad"],target] if ticks == 64 else [state["reference_q_rad"]]
    q,v = map(np.array,(state["q_rad"],state["qd_rad_s"]))
    rows, samples, stocks = [], [], []
    previous = stop = None
    for tick in range(ticks+1):
        ref, speed, acc = loaded.reference(knots,[ticks],tick)
        row = dict(tick=tick,time_s=tick/32,q_rad=q.tolist(),qd_rad_s=v.tolist(),
                   reference_q_rad=ref.tolist(),error_m=math.dist(forward_kinematics(arm,q).tool_position(),goal),command=None)
        rows.append(row)
        stocks.append(measure(row))
        applied = None
        if tick < ticks:
            accel = acc + 36*(ref-q) + 12*(speed-v)
            rigid = loaded.payload.torque(arm,q,v,accel,loaded.MASS)
            request = transfer.controller.compensate(rigid,accel,shoulder,inertia)
            cap = limits["torque_cap_nm"]
            applied = np.clip(request,-cap,cap)
            row["command"] = dict(requested_nm=request.tolist(),applied_nm=applied.tolist(),
                                  clipped_joints=np.flatnonzero(request!=applied).tolist())
        for side,tau in (("incoming",previous),("outgoing",applied)):
            if tau is not None:
                b = beam.response(arm,section,(q,v,solve(arm,q,v,tau,2700.)),loaded.MASS,tau,elbow)
                samples.append(dict(tick=tick,side=side,stress_pa=b["peak_stress_pa"],displacement_m=b["tip_displacement_m"]))
        if applied is None:
            break
        for sub in range(8):
            q,v = loaded.replay.SCHEDULE.servo.midpoint_step(arm,q,v,applied,1/256,plant_acceleration=solve)
            if not np.isfinite([q,v]).all() or not arm.within_limits(q,tol=0.):
                stop = dict(tick=tick,substep=sub+1,reason="nonfinite_or_travel",q_rad=q.tolist(),qd_rad_s=v.tolist())
                break
        if stop:
            break
        previous = applied
    complete = stop is None and rows[-1]["tick"] == ticks
    joint_error = max(abs(q-np.array(target))) if complete else None
    terminal_speed = max(abs(v)) if complete else None
    commands = [r["command"] for r in rows if r["command"]]
    clips = sum(bool(c["clipped_joints"]) for c in commands)
    peaks = {k:max(s[k] for s in samples) for k in ("stress_pa","displacement_m")}
    checks = dict(completed=complete,unclipped=clips==0,
                  stock=all(len(s["pairs"])==10 and all(p["status"]=="positive_gap" for p in s["pairs"]) for s in stocks),
                  stress_pa=peaks["stress_pa"]<=limits["stress_limit_pa"],displacement_m=peaks["displacement_m"]<=limits["displacement_limit_m"],
                  tracking=complete and rows[-1]["error_m"]<=limits["goal_limit_m"],
                  terminal_joint=bool(complete and joint_error<=protocol["joint_endpoint_limit_rad"]),
                  terminal_speed=bool(complete and terminal_speed<=protocol["terminal_speed_limit_rad_s"]))
    return dict(ticks=ticks,source_reference_sha256=source.digest([dict(time_s=r["time_s"],reference_q_rad=r["reference_q_rad"]) for r in rows]),
                checks=checks,stop=stop,clipped_commands=clips,peak_requested_nm=max(max(map(abs,c["requested_nm"])) for c in commands),
                **peaks,min_gap_mm=min(p["distance_mm"] for s in stocks for p in s["pairs"]),joint_error_rad=joint_error,
                terminal_speed_rad_s=terminal_speed,trace=rows,trace_sha256=source.digest(rows),stock_sha256=source.digest(stocks),beam=samples)


def task_after_release(released, arm, state, goal, limits, model, base, inertia, measure):
    if not released:
        return dict(status="blocked_commissioning",request=None,decision=None,ik=None,run=None)
    tool = forward_kinematics(arm,state["q_rad"]).tool_position().tolist()
    request = dict(tool_xyz=tool,goal_xyz=goal)
    decision = transfer.adapter.infer(base,model,tool,goal)
    result = dict(request=request,decision=decision,status="abstained",ik=None,run=None)
    if decision["command_m"] is None:
        return result
    ik = source.radial.bc.solve_position(arm,decision["command_m"],state["q_rad"],.0001,[4.]*6,70,2700.)
    result.update(ik=ik,status="ik_failed")
    if ik["position_status"]=="reached" and ik["within_joint_limits"]:
        run = transfer.replay(arm,measure,state,ik["retarget_q_rad"],goal,limits,inertia,inertia)
        result.update(run=run,status="passed" if run["passed"] else "failed")
    return result


def audit():
    pin = source.radial.previous.pinned
    prep,settled,task = [pin(source.ARCHIVE.with_name(n),sha) for n,sha in PINS.items()]
    c = prep["cases"]["short"]
    original, = [r for r in c["runs"] if r["ticks"]==64]
    hold_control = settled["cases"]["short"]["hold"]
    donor = source.radial.bc._changed_forearm_length(source.radial.bc.build_arm(),-.02)
    arm = source.transfer.wall.section_arm(donor,(40,80,3.5))
    limits = prep["limits"]
    state = dict(q_rad=c["start_q_rad"],qd_rad_s=[0.]*6,reference_q_rad=c["start_q_rad"])
    zero_start = {k:hold_control["terminal"][k] for k in STATE}
    if (task["start_sha256"]!=source.digest(zero_start) or task["design_sha256"]!=c["design_sha256"]
            or source.transfer.wall.properties(arm)["design_sha256"]!=c["design_sha256"] or task["limits"]!=limits
            or not settled["cases"]["short"]["released"] or any(original["initial"][k]!=state[k] for k in STATE)
            or any(hold_control["start"][k]!=original["terminal"][k] for k in STATE)
            or tuple(task["task"]["goal_m"])!=transfer.GOAL_M
            or (prep["control_hz"],prep["plant_hz"],prep["kp"],prep["kd"],prep["payload_kg"])!=(32,256,36,12,.125)):
        raise ValueError("Commissioning, zero-rotor control, or lateral task lineage changed")
    name = "embodiment-radial-lateral-adaptation-v1.json"
    model = pin(source.ARCHIVE.with_name(name),task["sources"][name])["adapted_model"]
    base = pin(source.radial.ARCHIVE,source.RADIAL_SHA)["model"]
    if source.digest(model)!=task["policy_sha256"] or source.digest(base)!=model["base_sha256"]:
        raise ValueError("Frozen policy mismatch")
    inertia = transfer.prior.sizing.references()[transfer.controller.PART]["ideal_output_rotor_inertia_kg_m2"]
    measure = transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
    motion = phase(arm,measure,state,c["target_q_rad"],c["target_tcp_m"],64,inertia,prep)
    if motion["checks"]["completed"] and motion["source_reference_sha256"]!=original["reference_sha256"]:
        raise ValueError("Movement reference mismatch")
    hold = None
    released = False
    if all(motion["checks"][k] for k in MOTION_GATES):
        state = {k:motion["trace"][-1][k] for k in STATE}
        hold = phase(arm,measure,state,c["target_q_rad"],c["target_tcp_m"],16,inertia,prep)
        if hold["checks"]["completed"] and hold["source_reference_sha256"]!=hold_control["references_sha256"]:
            raise ValueError("Hold reference mismatch")
        released = all(hold["checks"].values())
        state = {k:hold["trace"][-1][k] for k in STATE}
    task_row = task_after_release(released,arm,state,list(transfer.GOAL_M),limits,model,base,inertia,measure)
    return dict(schema="daedalus.lateral_rotor_commission.v1",sources=PINS,design_sha256=c["design_sha256"],
                policy_sha256=task["policy_sha256"],inertia_kg_m2=inertia,goal_m=list(transfer.GOAL_M),limits=limits,
                movement=motion,hold=hold,released=released,task=task_row,
                zero_control=dict(movement_trace_sha256=original["trace_sha256"],movement_checks=original["checks"],
                                  hold_trace_sha256=hold_control["trace_sha256"],hold_checks=hold_control["checks"],
                                  terminal_joint_error_rad=settled["cases"]["short"]["terminal_joint_error_rad"],
                                  terminal_speed_rad_s=settled["cases"]["short"]["terminal_speed_rad_s"],
                                  task_error_m=task["runs"]["zero"]["terminal_error_m"],task_pass=task["runs"]["zero"]["passed"]))


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))
