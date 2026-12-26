"""Commission a 3.9 mm arm with a bounded model-based gravity correction."""
import json
import math
import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_stepped_thin_hold_choice as holds

prior = holds.prior
loaded, payload, source = prior.replay.loaded, prior.replay.payload, prior.source
SHA = "fb65051327480df52534531b5ef4962318671343a95fb55158a538554b7e0696"
ARCHIVE = holds.ARCHIVE.with_name("embodiment-stepped-gravity-correction-v1.json")
# Five percent of the original 4 Nm command cap, applied componentwise.
BIAS_LIMIT_NM = 0.2


def correction(plant, controller, q):
    rest = np.zeros_like(q)
    difference = (loaded.payload.torque(plant, q, rest, rest, payload.MASS)
                  - loaded.payload.torque(controller, q, rest, rest, payload.MASS))
    return np.clip(difference, -BIAS_LIMIT_NM, BIAS_LIMIT_NM)


def movement(arm, controller_arm, measure, state, target, goal, ticks, inertia, protocol):
    limits = protocol["limits"]
    shoulder, = [i for i,j in enumerate(arm.actuated_joints()) if j.name == "j2_shoulder"]
    elbow, = [i for i,j in enumerate(arm.actuated_joints()) if j.child == "forearm"]
    solve = payload.plant(shoulder,inertia,payload.MASS)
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
            rigid = loaded.payload.torque(controller_arm,q,v,accel,payload.MASS)
            bias = correction(arm, controller_arm, q)
            rigid = rigid + bias
            request = payload.controller.compensate(rigid,accel,shoulder,inertia)
            cap = limits["torque_cap_nm"]
            applied = np.clip(request,-cap,cap)
            row["command"] = dict(requested_nm=request.tolist(),applied_nm=applied.tolist(),
                                  gravity_correction_nm=bias.tolist(), clipped_joints=np.flatnonzero(request!=applied).tolist())
        for side,tau in (("incoming",previous),("outgoing",applied)):
            if tau is not None:
                b = beam.response(arm,section,(q,v,solve(arm,q,v,tau,2700.)),payload.MASS,tau,elbow)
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
    history = pin(holds.ARCHIVE, SHA)
    baseline = pin(prior.ARCHIVE, history["parent_sha256"])
    name = "embodiment-arch-commissioning-dynamics-v1.json"
    protocol = pin(ARCHIVE.with_name(name), history["protocol_sha256"])
    setup = protocol["cases"]["short"]
    donor = source.radial.bc._changed_forearm_length(source.radial.bc.build_arm(), -.02)
    plant, controller = [source.transfer.wall.section_arm(donor, (40,80,w)) for w in (3.9,4.)]
    if ([source.transfer.wall.properties(a)["design_sha256"] for a in (plant,controller)]
            != [history["plant_sha256"],history["controller_sha256"]]
            or history["payload_kg"] != payload.MASS or history["limits"] != protocol["limits"]):
        raise ValueError("Changed comparison models, load or limits")
    measure = prior.prep.transfer.prior.sizing.physics.schedule.stock_evaluator(plant)
    state = baseline["folded_start"]
    phases = {}
    for key, ticks in [("movement",64), ("hold",16)]:
        if state is None:
            phases[key] = None
            continue
        run = movement(plant, controller, measure, state, setup["target_q_rad"], setup["target_tcp_m"],
                       ticks, history["rotor_inertia_kg_m2"], protocol)
        if run["checks"]["completed"] and run["source_reference_sha256"] != baseline[key]["source_reference_sha256"]:
            raise ValueError("Changed commissioning reference")
        state = prior.advance(run, state, prior.rivet.commission.commission.MOTION_GATES if key=="movement" else run["checks"])
        phases[key] = run
    return dict(schema="daedalus.stepped_gravity_correction.v1", source_sha256=SHA,
                baseline_sha256=history["parent_sha256"], protocol_sha256=history["protocol_sha256"],
                plant_sha256=history["plant_sha256"], nominal_controller_sha256=history["controller_sha256"],
                payload_kg=payload.MASS, correction_limit_nm=BIAS_LIMIT_NM, correction_gain=1.,
                feedback_gains=[36,12],controller_hz=32,plant_hz=256,limits=protocol["limits"],
                joint_endpoint_limit_rad=protocol["joint_endpoint_limit_rad"],
                terminal_speed_limit_rad_s=protocol["terminal_speed_limit_rad_s"], baseline=history["candidates"],
                folded_start=baseline["folded_start"], **phases, release=state,
                mark_status="unassessed" if state else "blocked", mark_run=None)


if __name__ == "__main__":
    print(json.dumps(audit(), sort_keys=True, separators=(",", ":"), allow_nan=False))
