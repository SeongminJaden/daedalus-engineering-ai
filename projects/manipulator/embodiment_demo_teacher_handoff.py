"""Sustained deterministic teacher handoff from the clone's saved state at the
first positive-time authored development waypoint. Integrate Cartesian error
by trapezoids from the prior tick through the terminal sample, including the
first intervention interval. Each policy branch carries its own joints. Static
gravity demand and finite-difference joint travel describe a speed-limited
kinematic experiment. No learned adaptation, contact or inertial plant is modeled.
"""
import hashlib
import json

import numpy as np

from . import embodiment_demo_same_state_teacher as previous

SOURCE = ("embodiment-demo-same-state-teacher-v1.json",
          "1a551369b7592b0d1696a701542f00274b0696edc087d759c6b0e9a241ae0949")
gate, sim = previous.gate, previous.sim


def load(name,digest):
    raw = (gate.data/name).read_bytes()
    if hashlib.sha256(raw).hexdigest() != digest:
        raise ValueError(f"Changed source {name}")
    return json.loads(raw)


def metrics(boundary, rows):
    error_area = travel = 0.
    last = boundary
    for row in rows:
        error_area += (row["time_s"]-last["time_s"])*(last["error_m"]+row["error_m"])/2
        travel += float(np.linalg.norm(np.subtract(row["q_rad"],last["q_rad"]),ord=1))
        last = row
    return dict(error_integral_m_s=error_area, terminal_error_m=rows[-1]["error_m"],
                joint_absolute_travel_rad=travel, speed_clipped_updates=sum(r["speed_clipped"] for r in rows),
                peak_abs_holding_nm=max(max(map(abs,r["static_holding_nm"])) for r in rows))


def study():
    earlier = load(*SOURCE)
    parent = load(gate.PARENT,gate.PARENT_SHA)
    doc,sha = sim.load_demo(gate.data/gate.prior.source.SOURCE,"development")
    teacher, teacher_sha = sim.load_policy(gate.data/gate.prior.TEACHER)
    if (sha!=parent["sources"][gate.prior.source.SOURCE] or teacher_sha!=parent["sources"][gate.prior.TEACHER]
            or teacher["gain"]!=1. or "kinematic_rollout" not in doc["permitted_use"]
            or earlier["trajectory_group_id"]!=parent["trajectory_group_id"]):
        raise ValueError("Task, teacher, or permission changed")
    switch_time = doc["samples"][1]["t"]
    cases = []
    for run in parent["runs"]:
        if run["policy"]!="clone":
            continue
        arm = sim._changed_forearm_length(sim.build_arm(),run["change_m"])
        if sim._digest(arm.model_dump(mode="json"))!=run["design_sha256"] or sim._digest(run["rows"])!=run["trace_sha256"]:
            raise ValueError("Arm or baseline trace mismatch")
        checkpoint, = [r for r in earlier["rows"] if r["trace_sha256"]==run["trace_sha256"] and r["time_s"]==switch_time]
        start = checkpoint["tick"]
        boundary = run["rows"][start-1]
        q = np.asarray(boundary["q_rad"])
        controls = run["rows"][start:]
        if q.tolist()!=checkpoint["q_before_rad"] or sim._digest(controls[0])!=checkpoint["source_row_sha256"]:
            raise ValueError("Mismatched handoff state")
        rows = []
        for control in controls:
            tool = sim.forward_kinematics(arm,q).tool_position()
            goal = np.array(control["goal_m"])
            command = tool+(goal-tool)
            row = previous.step(arm,q,command,goal,control["dt_s"],parent)
            if not rows and row!=checkpoint["teacher"]:
                raise ValueError("First intervention differs from paired one-step control")
            row.update(tick=control["tick"],time_s=control["time_s"],goal_m=control["goal_m"],
                       q_before_rad=q.tolist(),command_m=command.tolist())
            q = np.array(row["q_rad"])
            row["static_holding_nm"] = sim.joint_torques(arm,q,parent["density_kg_m3"]).tolist()
            rows.append(row)
            if not row["within_limits"]:
                break
        cases.append(dict(design_sha256=run["design_sha256"],change_m=run["change_m"],trace_sha256=run["trace_sha256"],
                          switch_tick=start,boundary=boundary,teacher_rows=rows,
                          clone_outside_hull_updates=sum(c["outside_training_displacement_hull"] for c in controls),
                          teacher_status="completed" if rows[-1]["within_limits"] else "joint_limit",
                          common_horizon_s=rows[-1]["time_s"], teacher=metrics(boundary,rows),
                          clone=metrics(boundary,controls[:len(rows)])))
    return dict(schema="daedalus.demo_teacher_handoff.v1",scope=__doc__,sources={SOURCE[0]:SOURCE[1],**earlier["sources"]},
                switch_waypoint_time_s=switch_time,cases=cases,
                **{k:parent[k] for k in ("demo_id","split","trajectory_group_id","initial_q_rad","dt_s","speed_cap_rad_s",
                                         "density_kg_m3","position_tolerance_m","static_torque_caps_nm","payload_kg")})


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
