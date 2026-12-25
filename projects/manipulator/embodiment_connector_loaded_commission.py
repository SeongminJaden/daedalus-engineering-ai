"""Dual-drive folded-rest commissioning and branched connector inspection at 150 g."""
import json
import math

import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_connector_payload as payload

parent = payload.parent
edge = parent.edge
source = payload.source
commission = edge.prior.commission
choice = parent.panel.choice
loaded = payload.loaded
SHA = "75605d1470a21950f8f1ed32fa980be85897a58b5822feef36b7e60afc435acc"
ARCHIVE = source.ARCHIVE.with_name("embodiment-connector-loaded-commission-v1.json")


def phase(arm, measure, state, target, goal, ticks, inertia, protocol):
    limits = protocol["limits"]
    shoulder, = [i for i,j in enumerate(arm.actuated_joints()) if j.name == "j2_shoulder"]
    elbow, = [i for i,j in enumerate(arm.actuated_joints()) if j.child == "forearm"]
    solve = payload.plant(shoulder,inertia,payload.MASS)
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
            rigid = loaded.payload.torque(arm,q,v,accel,payload.MASS)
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


def run_site(arm,state,goal,inertia,measure,limits,policies):
    if state is None:
        return dict(status="blocked_commissioning",request=None,decision=None,ik=None,run=None)
    base,old,octant,teacher = policies
    request = dict(tool_xyz=forward_kinematics(arm,state["q_rad"]).tool_position().tolist(),goal_xyz=goal)
    original = edge.learned.adapter.infer(base,old,request["tool_xyz"],goal)
    adapted = edge.learned.infer(original,octant,request["tool_xyz"],goal)
    decision = adapted
    if adapted["command_m"] is None:
        decision = parent.supervisor.fallback_decision(dict(status="abstained",decision=adapted,ik=None,run=None),request,teacher)
    task = dict(request=request,original=original,octant=adapted,decision=decision,status="abstained",ik=None,run=None)
    if decision["command_m"] is None:
        return task
    ik = source.radial.bc.solve_position(arm,decision["command_m"],state["q_rad"],.0001,[4.]*6,70,2700.)
    task.update(status="ik_failed",ik=ik)
    if ik["position_status"]=="reached" and ik["within_joint_limits"]:
        run = payload.replay(arm,measure,state,ik["retarget_q_rad"],goal,limits,inertia,inertia,payload.MASS)
        task.update(status="passed" if run["passed"] else "failed",run=run)
    return task


def audit():
    pin = source.radial.previous.pinned
    conditional = pin(payload.ARCHIVE,SHA)
    connector = pin(parent.ARCHIVE,payload.SHA)
    prep_name = "embodiment-arch-commissioning-dynamics-v1.json"
    prep = pin(source.ARCHIVE.with_name(prep_name),commission.PINS[prep_name])
    pins = connector["sources"]
    def read(name):
        return pin(source.ARCHIVE.with_name(name),pins[name])
    ak80 = read(choice.PARENT)
    ak10 = read(edge.prior.PARENT)["candidate"]
    old = read("embodiment-radial-lateral-adaptation-v1.json")["adapted_model"]
    base = read(source.radial.ARCHIVE.name)["model"]
    octant = read(edge.learned.ARCHIVE.name)["model"]
    teacher = source.radial.bc.teacher()
    donor = source.radial.bc._changed_forearm_length(source.radial.bc.build_arm(),-.02)
    arm = source.transfer.wall.section_arm(donor,(40,80,3.5))
    c = prep["cases"]["short"]
    if (source.transfer.wall.properties(arm)["design_sha256"]!=connector["design_sha256"] or c["design_sha256"]!=connector["design_sha256"]
            or conditional["source_sha256"]!=payload.SHA or conditional["perturbed_payload_kg"]!=payload.MASS
            or source.digest(octant)!=connector["policy_sha256"] or source.digest(old)!=connector["baseline_sha256"]
            or source.digest(base)!=old["base_sha256"] or teacher["content_sha256"]!=connector["teacher_sha256"]
            or connector["limits"]!=prep["limits"] or connector["goals_m"]!=parent.GOALS):
        raise ValueError("Incompatible plant, commissioning, payload, supervisor or task")
    parts = edge.prior.transfer.prior.sizing.references()
    measure = edge.prior.transfer.prior.sizing.physics.schedule.stock_evaluator(arm)
    initial = dict(q_rad=c["start_q_rad"],qd_rad_s=[0.]*6,reference_q_rad=c["start_q_rad"])
    cases = {}
    for part,original in ((choice.AK10,ak10),(choice.AK80,ak80)):
        if any(initial[k]!=original["movement"]["trace"][0][k] for k in commission.STATE):
            raise ValueError("Different folded rest")
        inertia = parts[part]["ideal_output_rotor_inertia_kg_m2"]
        move = phase(arm,measure,initial,c["target_q_rad"],c["target_tcp_m"],64,inertia,prep)
        if move["checks"]["completed"] and move["source_reference_sha256"]!=original["movement"]["source_reference_sha256"]:
            raise ValueError("Movement reference mismatch")
        hold = release = None
        if all(move["checks"][k] for k in commission.MOTION_GATES):
            boundary = {k:move["trace"][-1][k] for k in commission.STATE}
            hold = phase(arm,measure,boundary,c["target_q_rad"],c["target_tcp_m"],16,inertia,prep)
            if hold["checks"]["completed"] and hold["source_reference_sha256"]!=original["hold"]["source_reference_sha256"]:
                raise ValueError("Hold reference mismatch")
            if all(hold["checks"].values()):
                release = {k:hold["trace"][-1][k] for k in commission.STATE}
        sites = {}
        for name,goal in parent.GOALS.items():
            prior = conditional["cases"][part]["sites"][name]
            task = run_site(arm,release,goal,inertia,measure,prep["limits"],(base,old,octant,teacher))
            sites[name] = dict(task=task,conditional_150g=prior["loaded"],conditional_trace_sha256=prior["run"]["trace_sha256"])
        cases[part] = dict(movement=move,hold=hold,release=release,release_sha256=source.digest(release) if release else None,
                           conditional_start_sha256=conditional["cases"][part]["start_sha256"],sites=sites,
                           passed=sum(r["task"]["status"]=="passed" for r in sites.values()),required=len(parent.GOALS))
    return dict(schema="daedalus.connector_loaded_commission.v1",sources={payload.ARCHIVE.name:SHA,parent.ARCHIVE.name:payload.SHA,
                prep_name:commission.PINS[prep_name],**pins},evaluation_use="reused_development",design_sha256=c["design_sha256"],
                policy_sha256=source.digest(octant),teacher_sha256=teacher["content_sha256"],goals_m=parent.GOALS,
                payload_kg=payload.MASS,tcp_local_offset_m=[0.,0.,0.],control_hz=32,plant_hz=256,
                commissioning_ticks=[64,16],task_ticks=16,limits=prep["limits"],cases=cases)


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))
