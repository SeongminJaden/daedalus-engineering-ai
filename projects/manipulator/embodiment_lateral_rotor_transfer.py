"""Predeclared opposite-side fiducial under the frozen lateral policy and three rotor controls."""
import json
import math

import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_lateral_rotor_compensation as controller
from . import embodiment_radial_lateral_adaptation as adapter

prior = controller.prior
source = prior.source
loaded = prior.loaded
GOAL_M = (.450, .156, .020)
SOURCE = "embodiment-lateral-rotor-compensation-v1.json"
SHA = "4867d0d6c0f7662702d8fd2e4572066c0a3f949a857de45076a1670e6db8dd14"


def replay(arm, measure, state, end, goal, limits, plant_inertia, controller_inertia):
    knots = [state["reference_q_rad"], end]
    q,v = map(np.array,(state["q_rad"],state["qd_rad_s"]))
    shoulder, = [i for i,j in enumerate(arm.actuated_joints()) if j.name == "j2_shoulder"]
    elbow, = [i for i,j in enumerate(arm.actuated_joints()) if j.child == "forearm"]
    solve = prior.plant(shoulder,plant_inertia)
    beam = loaded.replay.SCHEDULE.parent.beam.beam
    section = beam.section(arm)
    previous = stop = None
    rows, demands, stocks = [], [], []
    for tick in range(17):
        ref,speed,acc = loaded.reference(knots,[16],tick)
        error = math.dist(forward_kinematics(arm,q).tool_position(),goal)
        row = dict(tick=tick,q_rad=q.tolist(),qd_rad_s=v.tolist(),reference_q_rad=ref.tolist(),error_m=error,command=None)
        rows.append(row)
        stocks.append(measure(row))
        applied = None
        if tick < 16:
            acceleration = acc + 36*(ref-q) + 12*(speed-v)
            request = controller.compensate(loaded.payload.torque(arm,q,v,acceleration,loaded.MASS),
                                            acceleration,shoulder,controller_inertia)
            applied = np.clip(request,-limits["torque_cap_nm"],limits["torque_cap_nm"])
            row["command"] = dict(requested_nm=request.tolist(),applied_nm=applied.tolist(),
                                  clipped_joints=np.flatnonzero(request!=applied).tolist())
        for side,tau in (("incoming",previous),("outgoing",applied)):
            if tau is not None:
                b = beam.response(arm,section,(q,v,solve(arm,q,v,tau,2700.)),loaded.MASS,tau,elbow)
                demands.append(dict(tick=tick,side=side,stress_pa=b["peak_stress_pa"],displacement_m=b["tip_displacement_m"]))
        if applied is None:
            break
        for sub in range(8):
            q,v = loaded.replay.SCHEDULE.servo.midpoint_step(arm,q,v,applied,1/256,plant_acceleration=solve)
            if not np.isfinite([q,v]).all() or not arm.within_limits(q,tol=0.):
                stop = dict(tick=tick,substep=sub+1,reason="nonfinite_or_travel")
                break
        if stop:
            break
        previous = applied
    commands = [r["command"] for r in rows if r["command"]]
    clips = sum(bool(c["clipped_joints"]) for c in commands)
    peaks = {k:max(s[k] for s in demands) for k in ("stress_pa","displacement_m")}
    checks = dict(completed=stop is None and rows[-1]["tick"]==16,unclipped=clips==0,
                  stock=all(len(s["pairs"])==10 and all(p["status"]=="positive_gap" for p in s["pairs"]) for s in stocks),
                  tracking=error<=limits["goal_limit_m"] if not stop else None,
                  stress_pa=peaks["stress_pa"]<=limits["stress_limit_pa"], displacement_m=peaks["displacement_m"]<=limits["displacement_limit_m"])
    return dict(plant_inertia_kg_m2=plant_inertia,controller_inertia_kg_m2=controller_inertia,
                checks=checks,passed=all(v is True for v in checks.values()),stop=stop,terminal_error_m=error if not stop else None,
                clipped_commands=clips,peak_requested_nm=max(max(map(abs,c["requested_nm"])) for c in commands),
                min_gap_mm=min(p["distance_mm"] for s in stocks for p in s["pairs"]),**peaks,beam=demands,
                stock_sha256=source.digest(stocks),trace_sha256=source.digest(rows),trace=rows)


def evaluate(arm,state,goal,decision,inertia,limits):
    modes = {"zero":(0.,0.),"ak80_original":(inertia,0.),"ak80_compensated":(inertia,inertia)}
    blocked = dict.fromkeys(modes)
    if decision["command_m"] is None:
        return dict(status="policy_abstained",ik=None,runs=blocked)
    ik = source.radial.bc.solve_position(arm,decision["command_m"],state["q_rad"],.0001,[4.]*6,70,2700.)
    if ik["position_status"]!="reached" or not ik["within_joint_limits"]:
        return dict(status="ik_failed",ik=ik,runs=blocked)
    measure = prior.sizing.physics.schedule.stock_evaluator(arm)
    return dict(status="evaluated",ik=ik,runs={k:replay(arm,measure,state,ik["retarget_q_rad"],goal,limits,*pair)
                                               for k,pair in modes.items()})


def audit():
    name = "embodiment-radial-lateral-adaptation-v1.json"
    train_name = "embodiment-behavior-clone-train-v1.json"
    train_sha = adapter.seam.PINS["behavior-clone-train"]
    pins = {SOURCE:SHA,name:prior.sizing.prior.choice.PINS["radial-lateral-adaptation"],
            source.radial.ARCHIVE.name:source.RADIAL_SHA,prior.sizing.TOL.name:prior.sizing.TOL_SHA,train_name:train_sha}
    dev,adapt,base,tolerance,train = [source.radial.previous.pinned(source.ARCHIVE.with_name(n),sha) for n,sha in pins.items()]
    group = adapt["evaluation"]["3.5"]
    state = tolerance["cases"]["3.5"]["start"]
    donor = source.radial.bc._changed_forearm_length(source.radial.bc.build_arm(),-.02)
    arm = source.transfer.wall.section_arm(donor,(40,80,3.5))
    excluded = {tuple(s["goal_xyz"]) for e in train["episodes"] for s in e["samples"]}
    excluded.update(tuple(r["goal_xyz"]) for r in adapt["training"]["rows"])
    excluded.update(map(tuple,adapter.seam.SPEC["goals_m"]+adapt["heldout_task"]["independent_sites_m"]))
    model = adapt["adapted_model"]
    if (GOAL_M in excluded or tuple(dev["goal_m"]) == GOAL_M or dev["policy_sha256"] != source.digest(model)
            or model["train_sha256"]!=source.digest(adapt["training"]) or model["base_sha256"]!=source.digest(base["model"])
            or source.digest(state)!=group["start_sha256"] or group["start_sha256"]!=dev["start_sha256"]
            or source.transfer.wall.properties(arm)["design_sha256"]!=dev["design_sha256"] or adapt["limits"]!=dev["limits"]
            or dev["inertia_kg_m2"]!=prior.sizing.references()[controller.PART]["ideal_output_rotor_inertia_kg_m2"]):
        raise ValueError("Invalid target separation or controller, policy, state or design lineage")
    tool = forward_kinematics(arm,state["q_rad"]).tool_position().tolist()
    goal = list(GOAL_M)
    decision = adapter.infer(base["model"],model,tool,goal)
    return dict(schema="daedalus.lateral_rotor_transfer.v1",task=dict(id="opposite_fiducial_001",goal_m=goal,
                frame="world_coincident_with_arm_base",split="independent_authored_target",ticks=16),
                sources=pins,limits=dev["limits"],policy_sha256=dev["policy_sha256"],design_sha256=dev["design_sha256"],
                start_sha256=dev["start_sha256"],controller_hz=32,plant_hz=256,payload_kg=loaded.MASS,
                request=dict(tool_xyz=tool,goal_xyz=goal),decision=decision,commissioning_with_rotor=None,
                **evaluate(arm,state,goal,decision,dev["inertia_kg_m2"],dev["limits"]))


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,separators=(",",":"),allow_nan=False))
