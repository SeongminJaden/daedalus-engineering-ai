"""One-update teacher intervention at authored waypoints on clone-visited states.

Each counterfactual starts at the archived ungated clone pre-update joints and
discards its result before the next waypoint. Both actions use identical
position IK and joint-speed clipping. Positive error change means the teacher
increased endpoint error. Extrapolated clone commands remain explicitly flagged.
Only the synthetic inspection-stair development family is evaluated.
"""
import hashlib
import json
import math

import numpy as np

from . import embodiment_demo_clone_gate as gate

sim = gate.sim


def step(arm, q, command, goal, h, parent):
    ik = sim.solve_position(arm, command, q, parent["position_tolerance_m"],
                            parent["static_torque_caps_nm"],100,parent["density_kg_m3"])
    desired = np.asarray(ik["retarget_q_rad"])-q
    limit = h*parent["speed_cap_rad_s"]
    next_q = q+np.clip(desired,-limit,limit)
    actual = sim.forward_kinematics(arm,next_q).tool_position()
    error = math.dist(actual,goal)
    return dict(q_rad=next_q.tolist(),actual_m=actual.tolist(),error_m=error,
                goal_pass=error<=parent["position_tolerance_m"],speed_clipped=bool(np.any(abs(desired)>limit)),
                ik_status=ik["position_status"],within_limits=arm.within_limits(next_q,tol=0.))


def study():
    raw = (gate.data/gate.PARENT).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=gate.PARENT_SHA:
        raise ValueError("Changed rollout archive")
    p = json.loads(raw)
    doc,sha = sim.load_demo(gate.data/gate.prior.source.SOURCE,"development")
    if ("kinematic_rollout" not in doc["permitted_use"] or sha!=p["sources"][gate.prior.source.SOURCE]
            or p["split"]!=doc["split"] or p["trajectory_group_id"]!=sim._digest([doc["frame"],doc["units"],doc["samples"]])):
        raise ValueError("Wrong task or permission")
    for name,expected in p["sources"].items():
        if hashlib.sha256((gate.data/name).read_bytes()).hexdigest()!=expected:
            raise ValueError("Changed policy or demonstration source")
    rows = []
    for run in p["runs"]:
        if run["policy"]!="clone":
            continue
        arm = sim._changed_forearm_length(sim.build_arm(),run["change_m"])
        if sim._digest(arm.model_dump(mode="json"))!=run["design_sha256"] or sim._digest(run["rows"])!=run["trace_sha256"]:
            raise ValueError("Unmatched design or trace")
        for sample in doc["samples"][1:]:
            tick, = [r for r in run["rows"] if r["time_s"]==sample["t"]]
            q = np.asarray(tick["q_before_rad"])
            tool = sim.forward_kinematics(arm,q).tool_position()
            goal = np.asarray(tick["goal_m"])
            if (not np.allclose(goal,sample["xyz"],rtol=0,atol=1e-14) or tool.tolist()!=tick["tool_before_m"]
                    or tick["response"]["command_target_xyz_m"]!=tick["command_m"]):
                raise ValueError("Request/target or start pose mismatch")
            clone = step(arm,q,tick["command_m"],goal,tick["dt_s"],p)
            if any(clone[k]!=tick[k] for k in ("q_rad","actual_m","error_m","goal_pass","speed_clipped")):
                raise ValueError("Archived clone control did not reproduce")
            teacher_command = tool+(goal-tool)
            teacher = step(arm,q,teacher_command,goal,tick["dt_s"],p)
            rows.append(dict(change_m=run["change_m"],design_sha256=run["design_sha256"],trace_sha256=run["trace_sha256"],
                             tick=tick["tick"],time_s=tick["time_s"],source_row_sha256=sim._digest(tick),
                             q_before_rad=q.tolist(),goal_m=goal.tolist(),clone_command_m=tick["command_m"],
                             teacher_command_m=teacher_command.tolist(),outside_hull=tick["outside_training_displacement_hull"],
                             clone=clone,teacher=teacher,teacher_minus_clone_error_m=teacher["error_m"]-clone["error_m"]))
    return dict(schema="daedalus.demo_same_state_teacher.v1",scope=__doc__,sources={gate.PARENT:gate.PARENT_SHA,**p["sources"]},
                **{k:p[k] for k in ("split","trajectory_group_id","demo_id","initial_q_rad","dt_s","speed_cap_rad_s",
                                     "position_tolerance_m","static_torque_caps_nm","density_kg_m3","payload_kg")},rows=rows)


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
