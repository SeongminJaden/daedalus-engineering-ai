"""One 150 g stepped mark on a thinner plant with the nominal inverse-dynamics controller."""
import json
import math
import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_stepped_wall_tolerance as tol

paired,source,prep=tol.paired,tol.source,tol.prep
payload,loaded=paired.loaded_trial.payload,prep.loaded
SHA="1bc377dfb7d07eaa4e8c5244468ee9ead6bf8390d9db8b384917539de83ff7a2"
ARCHIVE=tol.ARCHIVE.with_name("embodiment-stepped-thin-plant-v1.json")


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
            request = payload.controller.compensate(rigid,accel,shoulder,inertia)
            cap = limits["torque_cap_nm"]
            applied = np.clip(request,-cap,cap)
            row["command"] = dict(requested_nm=request.tolist(),applied_nm=applied.tolist(),
                                  clipped_joints=np.flatnonzero(request!=applied).tolist())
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
    pin=source.radial.previous.pinned
    evidence=pin(tol.ARCHIVE,SHA)
    heavy=pin(paired.heavy.ARCHIVE,evidence["source_150g_sha256"])
    keyed=pin(paired.previous.ARCHIVE,paired.coverage.study.SHA)
    name="embodiment-arch-commissioning-dynamics-v1.json"
    protocol=pin(ARCHIVE.with_name(name),prep.commission.PINS[name])
    section=evidence["gauges"]["4.0"]
    marks=heavy["cases"]["4.0"]["marks"]
    if (heavy["bindings"]["stress_reserve"]["wall"]!="4.0" or
            heavy["bindings"]["stress_reserve"]["caps"]["stress_pa"]!=95000. or
            payload.MASS!=heavy["task"]["payload_kg"] or heavy["limits"]!=protocol["limits"] or
            evidence["decision_seal_sha256"]!=heavy["pre_inference_seal_sha256"] or
            any(m["status"]!="passed" for m in marks)):
        raise ValueError("Changed donor, payload or decision")
    site=max(range(len(marks)),key=lambda i:marks[i]["run"]["stress_pa"])
    mark=marks[site]
    fixed=section["marks"]["150"][str(site)]
    if fixed["trace_sha256"]!=source.digest(mark["run"]["trace"]) or fixed["goal_m"]!=mark["goal_m"]:
        raise ValueError("Fixed-motion witness mismatch")
    donor=source.radial.bc._changed_forearm_length(source.radial.bc.build_arm(),-.02)
    arms={w:source.transfer.wall.section_arm(donor,(40,80,float(w))) for w in ("4.0","3.9")}
    inertia=keyed["identities"][paired.trial.SPEC["drive"]]["inertia_kg_m2"]
    goal,state,target=mark["goal_m"],mark["start"],mark["ik"]["retarget_q_rad"]
    cases={}
    for w,arm in arms.items():
        design=source.transfer.wall.properties(arm)["design_sha256"]
        if design!=section["variants"][w]["geometry_sha256"] or forward_kinematics(arm,state["q_rad"]).tool_position().tolist()!=mark["request"]["tool_xyz"]:
            raise ValueError("Changed assembly or start FK")
        measure=prep.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
        run=movement(arm,arms["4.0"],measure,state,target,goal,16,inertia,protocol)
        if w=="4.0" and (run!=mark["run"] or design!=heavy["cases"]["4.0"]["design_sha256"]):
            raise ValueError("Nominal archive parity failed")
        gates={k:run["checks"][k] for k in mark["gates"]}
        cases[w]=dict(plant_sha256=design,run=run,gates=gates,passed=all(gates.values()),
                      stress_reserve_pass=run["stress_pa"]<=95000.,
                      peak_applied_nm=max(abs(t) for r in run["trace"] if r["command"] for t in r["command"]["applied_nm"]),
                      fixed_motion_peaks=fixed["variants"][w])
    return dict(schema="daedalus.stepped_thin_plant.v1",source_sha256=SHA,donor_sha256=evidence["source_150g_sha256"],
                decision_seal_sha256=evidence["decision_seal_sha256"],site=site,goal_m=goal,policy_sha256=heavy["model_sha256"],
                request=mark["request"],decision=mark["policy"],ik_sha256=source.digest(mark["ik"]),
                controller_design_sha256=cases["4.0"]["plant_sha256"],payload_kg=payload.MASS,
                controller_hz=32,plant_hz=256,limits=heavy["limits"],start_sha256=source.digest(state),
                origin="prescribed nominal 4 mm achieved loaded approach",deviation_commissioning=None,cases=cases)


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))
