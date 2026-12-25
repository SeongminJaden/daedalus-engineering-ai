"""One four-second alternative to the pinned failed two-second commissioning movement."""
import json
import math
import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_lateral_rotor_commission as commission
from . import embodiment_bayonet_wall_commission as baseline

source, loaded, transfer = commission.source, commission.loaded, commission.transfer
SHA = "0e0e688c3d7a76f7179bf892d5118b2d8d8f6bd1398c8077bbec783a31ac2f50"
ARCHIVE = baseline.ARCHIVE.with_name("embodiment-bayonet-wall-commission-retime-v1.json")


def movement(arm, measure, state, target, goal, ticks, inertia, protocol):
    limits = protocol["limits"]
    shoulder, = [i for i,j in enumerate(arm.actuated_joints()) if j.name == "j2_shoulder"]
    elbow, = [i for i,j in enumerate(arm.actuated_joints()) if j.child == "forearm"]
    solve = transfer.prior.plant(shoulder,inertia)
    beam = loaded.replay.SCHEDULE.parent.beam.beam
    section = beam.section(arm)
    knots = [state["reference_q_rad"],target]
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


def audit():
    pin = source.radial.previous.pinned
    old = pin(baseline.ARCHIVE,SHA)
    name = "embodiment-arch-commissioning-dynamics-v1.json"
    protocol = pin(ARCHIVE.with_name(name),commission.PINS[name])
    setup = dict(protocol,limits=old["new_limits"])
    c = protocol["cases"]["short"]
    state = dict(q_rad=c["start_q_rad"],qd_rad_s=[0.]*6,reference_q_rad=c["start_q_rad"])
    donor = source.radial.bc._changed_forearm_length(source.radial.bc.build_arm(),-.02)
    arm = source.transfer.wall.section_arm(donor,(40,80,4.))
    if (source.transfer.wall.properties(arm)["design_sha256"]!=old["identity"]["arm_sha256"]
            or source.digest(state)!=old["folded_rest_sha256"] or setup["limits"]["torque_cap_nm"]!=3.5
            or setup["limits"]!=dict(protocol["limits"],torque_cap_nm=3.5)
            or old["movement"]["trace"][-1]["reference_q_rad"]!=c["target_q_rad"]
            or old["failed_movement_gates"]!=["unclipped"]):
        raise ValueError("Different assembly, rest, destination, limits or baseline")
    measure = transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
    inertia = old["identity"]["inertia_kg_m2"]
    run = movement(arm,measure,state,c["target_q_rad"],c["target_tcp_m"],128,inertia,setup)
    failures = [k for k in commission.MOTION_GATES if not run["checks"][k]]
    hold = released = None
    if not failures:
        start = baseline.parity.state(run["trace"][-1])
        hold = commission.phase(arm,measure,start,c["target_q_rad"],c["target_tcp_m"],16,inertia,setup)
        if all(hold["checks"].values()):
            released = baseline.parity.state(hold["trace"][-1])
    return dict(schema="daedalus.bayonet_wall_commission_retime.v1", baseline_sha256=SHA,protocol_sha256=commission.PINS[name],
                identity=old["identity"],task_sha256=old["task_sha256"],goals_m=old["goals_m"],limits=setup["limits"],
                folded_rest_sha256=old["folded_rest_sha256"],duration_s=[2.,4.],old_deadline_tick=64,
                baseline_trace_sha256=old["movement"]["trace_sha256"],baseline_clipped_commands=old["movement"]["clipped_commands"],
                baseline_peak_requested_nm=old["movement"]["peak_requested_nm"],movement=run,failed_movement_gates=failures,
                hold=hold,release=released,positioning_status="unassessed" if released else "blocked_commissioning",
                contact=None)


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))
