"""Synthetic feedback experiment driven by finite-difference joint references.

At each 50 ms left knot, read its archived position, first derivative and
second derivative, evaluate computed torque on the original base model at
the actual plant state, clamp and hold torque over twenty midpoint steps.
Start at the first archived q and its branch-local one-sided derivative.
The reference and this servo convention are offline constructions. Outputs
are simulated commands and states, not historical or hardware measurements.
"""
import json
import math

import numpy as np
from . import embodiment_behavior_clone_feedback as servo
from . import embodiment_demo_handoff_difference_demand as demand

SOURCE = ("embodiment-demo-handoff-difference-demand-v1.json",
          "398b75d98d77cebaef8a06415391dce2b181022cfb12879906dc1a20eec990a7")
SUBSTEPS = 20


def run(controller,plant,refs,goals):
    q = np.array(refs[0]["q_rad"])
    v = np.array(refs[0]["qd_rad_s"])
    cap = servo.dynamics.LIMIT_NM
    rows = []
    failure = None
    for i,r in enumerate(refs):
        target = goals[i]
        xyz = servo.forward_kinematics(plant,q).tool_position()
        row = dict(tick=r["tick"],time_s=r["time_s"],q_rad=q.tolist(),qd_rad_s=v.tolist(),
                   goal_m=target,task_error_m=math.dist(xyz,target),
                   joint_reference_error_rad=float(np.linalg.norm(q-r["q_rad"])), command=None)
        rows.append(row)
        if i==len(refs)-1:
            break
        acc = np.array(r["qdd_rad_s2"])+servo.KP*(r["q_rad"]-q)+servo.KD*(r["qd_rad_s"]-v)
        tau = servo.requested_torque(controller,q,v,acc)
        applied = np.clip(tau,-cap,cap)
        row["command"] = dict(requested_nm=tau.tolist(),applied_nm=applied.tolist(),
                              clipped=bool(np.any(applied!=tau)))
        for j in range(SUBSTEPS):
            q,v = servo.midpoint_step(plant,q,v,applied,demand.DT/SUBSTEPS)
            if not np.isfinite([q,v]).all() or not plant.within_limits(q,tol=0.):
                failure = dict(tick=r["tick"],substep=j+1,reason="nonfinite_or_joint_limit")
                break
        if failure:
            break
    commands = [r["command"] for r in rows if r["command"]]
    applied = np.asarray([c["applied_nm"] for c in commands])
    return dict(rows=rows,failure=failure,clipped_commands=sum(c["clipped"] for c in commands),
                peak_abs_applied_nm=np.max(abs(applied),axis=0).tolist(),
                peak_task_error_m=max(r["task_error_m"] for r in rows),
                terminal_task_error_m=None if failure else rows[-1]["task_error_m"],
                peak_joint_reference_error_rad=max(r["joint_reference_error_rad"] for r in rows))


def study():
    prior = demand.contract.grid.repair.source.choice.prior
    data = prior.load(*SOURCE)
    handoff = prior.load(*demand.contract.grid.repair.source.choice.SOURCE)
    original = prior.load(prior.gate.PARENT,prior.gate.PARENT_SHA)
    pair, = [c for c in handoff["cases"] if c["change_m"]==-.02]
    clone, = [r for r in original["runs"] if r["trace_sha256"]==pair["trace_sha256"]]
    arms = []
    for height,sha in zip(data["model_order_height_mm"],data["design_sha256"],strict=True):
        arm = prior.sim._changed_forearm_length(prior.sim.build_arm(),-.02)
        arm.link("base_column").genome.section.outer_height_m = height/1000
        if prior.sim._digest(arm.model_dump(mode="json"))!=sha:
            raise ValueError("Changed reference design")
        arms.append(arm)
    branches = {}
    for name,suffix in (("clone",clone["rows"][pair["switch_tick"]:]),("teacher",pair["teacher_rows"])):
        rows = [pair["boundary"],*suffix]
        refs = data["branches"][name]["rows"]
        for r,k in zip(rows,refs,strict=True):
            if prior.sim._digest(r)!=k["source_row_sha256"] or (r["time_s"],r["q_rad"])!=(k["time_s"],k["q_rad"]):
                raise ValueError("Unmatched frozen joint reference or goal")
        branches[name] = dict(reference_sha256=prior.sim._digest(refs),runs=[
            dict(plant_sha256=sha,**run(arms[0],arm,refs,[r["goal_m"] for r in rows]))
            for arm,sha in zip(arms,data["design_sha256"],strict=True)])
    return dict(schema="daedalus.demo_handoff_reference_feedback.v1",scope=__doc__,sources={SOURCE[0]:SOURCE[1],**data["sources"]},
                controller_sha256=data["design_sha256"][0],model_order_height_mm=data["model_order_height_mm"],
                kp=servo.KP,kd=servo.KD,limit_nm=servo.dynamics.LIMIT_NM,control_hz=20,plant_hz=400,
                branches=branches,**{k:data[k] for k in ("split","trajectory_group_id","joint_names","clone_outside_hull_updates",
                                                         "density_kg_m3","payload_kg")})


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
