"""First registered arch origin, actual-FK requests, frozen models, and half-second direct joint references."""
import json
import math

import numpy as np
from scipy.spatial import ConvexHull
from core.assembly import forward_kinematics
from . import embodiment_arch_clone_residual_transfer as source
from . import embodiment_detour_short_loaded as physics

SHA = "0a3b02603b99c8361b6b0f32fa783100b84bfb4669afb1016284bad8ff48cf8d"
ARCHIVE = source.ARCHIVE.with_name("embodiment-arch-residual-execution-v1.json")
LIMITS = dict(goal_limit_m=.001,torque_cap_nm=4.,stress_limit_pa=100000.,displacement_limit_m=.5e-6)


def dispatch(name,model,tool,goal):
    req=source.gate.adapter.make_request(tool,goal)
    if name=="baseline":
        d=source.gate.gated_infer(req)
        command=d["clone_response"]["command_target_xyz_m"] if d["clone_response"] else None
        return dict(status=d["status"],command_m=command,distance_m=d["max_signed_facet_distance_m"])
    if name!="adapted":
        raise ValueError("Unknown model")
    delta=np.subtract(goal,tool)
    planes=ConvexHull(model["support"]).equations
    distance=float(max(planes[:,:3]@delta+planes[:,3]))
    command=(tool+delta@np.array(model["weights"])).tolist() if distance<=source.gate.EPS_M else None
    return dict(status="issued" if command else "abstained_outside_hull",distance_m=distance,command_m=command)


def branch(arm,model,name,points,initial,measure):
    q=np.array(initial)
    v=np.zeros(6)
    prior_q=q.tolist()
    rows=[]
    active=True
    for i,goal in enumerate(points[1:],1):
        row=dict(site=i,goal_m=goal,deadline_s=i*.5,request=None,decision=None,ik=None,run=None,status="blocked_by_predecessor")
        rows.append(row)
        if not active:
            continue
        tool=forward_kinematics(arm,q).tool_position().tolist()
        req=dict(tool_xyz=tool,goal_xyz=goal,model_sha256=source.bc._digest(model) if name=="adapted" else source.bc.CHECKPOINT_SHA)
        d=dispatch(name,model,tool,goal)
        cmd=d["command_m"]
        row.update(request=req,request_sha256=source.bc._digest(req),decision=d)
        active=False
        if cmd is None:
            row["status"]="abstained"
            continue
        ik=source.bc.solve_position(arm,cmd,q,.0001,[4.]*6,70,2700.)
        row["ik"]=ik
        if ik["position_status"]!="reached" or not ik["within_joint_limits"]:
            row["status"]="ik_failed"
            continue
        knots=[prior_q,ik["retarget_q_rad"]]
        refs=[dict(time_s=t/32,reference_q_rad=physics.loaded.reference(knots,[16],t)[0].tolist()) for t in range(17)]
        sim,beam=physics.loaded.phase(arm,q,v,knots,[16],goal,refs,LIMITS)
        trace=sim["trace"]
        stock=[measure(s) for s in trace]
        failed=[dict(tick=s["hold_tick"],pair=p) for s in stock for p in s["pairs"] if p["status"]!="positive_gap"]
        checks=dict(**beam["checks"],completed=sim["completed"],unclipped=sim["clipped_commands"]==0,
                    sampled_stock_clear=not failed and all(len(s["pairs"])==10 for s in stock))
        active=all(x is True for x in checks.values())
        final=trace[-1]
        q,v=np.array(final["q_rad"]),np.array(final["qd_rad_s"])
        prior_q=final["reference_q_rad"]
        row.update(status="passed" if active else "failed",run=dict(start=trace[0],final=final,knots=knots,checks=checks,
            trace_sha256=source.bc._digest(trace),stock_sha256=source.bc._digest(stock),reference_sha256=source.bc._digest(refs),
            command_to_goal_m=math.dist(cmd,goal),achieved_to_command_m=math.dist(forward_kinematics(arm,q).tool_position(),cmd),
            metrics=physics.parent.metrics(sim,beam),pair_count=sum(len(s["pairs"]) for s in stock),
            min_gap_mm=min(p["distance_mm"] for s in stock for p in s["pairs"]),failed_pairs=failed))
    return rows


def audit():
    parent=source.pinned(source.ARCHIVE,SHA)
    data=source.pinned(source.EVALUATION,source.EVAL_SHA)
    source.bc.verify(data)
    model=parent["model"]
    task=next(source.bc.tasks("held_out"))
    record,=[r for r in data["rows"] if r["task"]==task and r["forearm_change_m"]==-.02]
    arm=source.bc._changed_forearm_length(source.bc.build_arm(),-.02)
    points=task["xyz_m"]
    if (source.bc._digest(arm.model_dump(mode="json"))!=record["design_sha256"] or
        source.bc._digest(model)!=parent["model_sha256"] or model["parent_checkpoint_sha256"]!=data["checkpoint_sha256"]
        or model["train_sha256"]!=data["train_sha256"] or data["dt_s"]!=.5 or
        [r["request"]["goal_xyz"] for r in parent["rows"] if r["task_id"]==task["task_id"]]!=points[1:]):
        raise ValueError("Model, design, clock or target lineage mismatch")
    init=source.bc.solve_position(arm,points[0],data["initial_joint_rad"],data["ik_tolerance_m"],data["output_limits_nm"],
                                  100,data["density_kg_m3"])
    if (not init["success"] or not math.isclose(init["retarget_error_m"],record["teacher"]["samples"][0]["goal_error_m"],abs_tol=1e-12)):
        raise ValueError("Archived synthetic teacher placement did not reproduce")
    q=init["retarget_q_rad"]
    measure=physics.schedule.stock_evaluator(arm)
    return dict(schema="daedalus.arch_residual_execution.v1",sources={source.ARCHIVE.name:SHA,source.EVALUATION.name:source.EVAL_SHA},
        task=task,design_sha256=record["design_sha256"],baseline_sha256=data["checkpoint_sha256"],adapted_sha256=parent["model_sha256"],
        limits=LIMITS,payload_kg=physics.loaded.MASS,control_hz=32,plant_hz=256,kp=36,kd=12,periods_per_leg=16,
        initialization=dict(seed_rad=data["initial_joint_rad"],ik=init,qd_rad_s=[0.]*6,stock=measure(dict(q_rad=q,tick=0))),
        branches={name:branch(arm,model,name,points,q,measure) for name in ("baseline","adapted")})


if __name__=="__main__":
    print(json.dumps(audit(),sort_keys=True,indent=2,allow_nan=False))
