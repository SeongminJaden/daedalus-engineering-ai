"""Bounded dynamic replay of copied and position-IK commands from a common physical state."""
import hashlib
import json
import math

import numpy as np

from . import embodiment_joint_demo_sequential_ik as static

source = static.source
servo = source.feedback.servo
STATIC_SHA = "33a837b2c3c6273c41d77453adb82dee947a1311d62d6f8964896516bdfed8d1"
COPIED_SHA = {
    "short": "28a75e64cc3c4ab715d5fbe85506e2cc9360232344c4494d0b9957473ac25248",
    "nominal": "77d042a850454731cffc8a1fc845131fea9cf476616ba5fcbf19b9d4b3ebdd79",
    "long": "1f5da47e50cd8d91a1f46b019fd5c7d9b9c6e603575d8fb4af003eaf6e7cc84d",
}
TASK = dict(task_id="joint-servo-goals-matched-start-001", creator="Daedalus Engineering AI",
            kind="project-authored synthetic comparison", permitted_use=["dynamic_retargeting_and_beam_evaluation"],
            split="development", static_task_sha256="36c05c63037fa6fb504686c8573219143d29bf716e0ba6ec0745245855e0837c")


def run(arm, rows, mode):
    q = np.asarray(rows[0]["command_q_rad"], dtype=float)
    v = np.zeros(6)
    initial = dict(q_rad=q.tolist(), qd_rad_s=v.tolist())
    section = source.beam.section(arm)
    cap = servo.dynamics.LIMIT_NM
    elbow = [j.name for j in arm.actuated_joints()].index("j3_elbow")
    records = []
    blocked = None
    for i, r in enumerate(rows):
        goal = r["goal_m"]
        reference = r["copied"] if mode == "copied" else r["ik"] if r["status"] == "converged" else None
        row = dict(pair_id=r["pair_id"], row_id=r["row_id"], goal_id=r["goal_id"], sample=i,
                   time_s=r["time_s"], goal_m=goal, original_command_q_rad=r["command_q_rad"],
                   static_status=r["status"], rejected_joints=r["rejected_joints"],
                   reference_q_rad=None if reference is None else reference["q_rad"],
                   achieved=None, command=None, beam=None)
        records.append(row)
        if goal is None:
            row["status"] = "source_rejected"
            blocked = blocked or dict(reason="source_rejected", sample=i)
            continue
        if blocked is not None:
            row["status"] = "blocked_suffix"
            continue
        xyz = servo.forward_kinematics(arm, q).tool_position()
        error = math.dist(xyz, goal)
        row["achieved"] = dict(q_rad=q.tolist(), qd_rad_s=v.tolist(), tcp_m=xyz.tolist(),
                               goal_error_m=error, goal_pass=error <= source.GOAL_TOL_M)
        if reference is None:
            row["status"] = "no_reference"
            blocked = dict(reason="no_reference", sample=i)
            continue
        row["status"] = "assessed"
        if i + 1 == len(rows) or rows[i+1]["goal_m"] is None:
            continue
        acc = np.zeros(6) + servo.KP*(reference["q_rad"]-q) + servo.KD*(np.zeros(6)-v)
        tau = servo.requested_torque(arm, q, v, acc)
        applied = np.clip(tau, -cap, cap)
        row["command"] = dict(requested_nm=tau.tolist(), applied_nm=applied.tolist(),
                              clipped=bool(np.any(tau != applied)))
        a = servo.forward_dynamics(arm, q, v, applied, 2700.)
        row["beam"] = source.beam.response(arm, section, (q,v,a), 0., applied, elbow)
        for j in range(source.feedback.SUBSTEPS):
            q, v = servo.midpoint_step(arm, q, v, applied, source.DT/source.feedback.SUBSTEPS)
            if not np.isfinite([q,v]).all() or not arm.within_limits(q, tol=0.):
                blocked = dict(reason="plant_stop", sample=i, substep=j+1)
                break
    measured = [r for r in records if r["achieved"]]
    commands = [r for r in measured if r["command"]]
    deadline = [r for r in records if r["goal_m"] is not None][-1]
    return dict(initial=initial, rows=records, termination=blocked,
                assessed_knots=len(measured), scored_passes=sum(r["achieved"]["goal_pass"] for r in measured),
                final_valid_goal_error_m=deadline["achieved"]["goal_error_m"] if deadline["achieved"] else None,
                issued_commands=len(commands), clipped_commands=sum(r["command"]["clipped"] for r in commands),
                peak_applied_nm=max((max(map(abs,r["command"]["applied_nm"])) for r in commands), default=None),
                peak_root_stress_pa=max((r["beam"]["peak_stress_pa"] for r in commands), default=None),
                peak_tip_displacement_m=max((r["beam"]["tip_displacement_m"] for r in commands), default=None))


def study():
    prior = static.study()
    raw = (json.dumps(prior,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
    if hashlib.sha256(raw).hexdigest()!=STATIC_SHA or prior["task_sha256"]!=TASK["static_task_sha256"]:
        raise ValueError("Static command or goal lineage mismatch")
    out = dict(schema="daedalus.joint_demo_ik_servo.v1", task=TASK, task_sha256=source._digest(TASK),
               static_sha256=STATIC_SHA, copied_servo_sha256=static.SERVO_SHA, source_lineage=prior["lineage"],
               control_hz=20, plant_hz=400, kp=servo.KP, kd=servo.KD, torque_cap_nm=servo.dynamics.LIMIT_NM,
               density_kg_m3=2700., payload_kg=0., goal_tolerance_m=source.GOAL_TOL_M, cases=[])
    for case, delta in zip(prior["cases"], (-.02,0.,.02), strict=True):
        arm = source._changed_forearm_length(source.build_arm(), delta)
        if source._digest(arm.model_dump(mode="json")) != case["design_sha256"]:
            raise ValueError("Static and dynamic models differ")
        copied = run(arm, case["rows"], "copied")
        parity = source._digest([[r["achieved"]["q_rad"], r["achieved"]["qd_rad_s"], r["command"], r["beam"],
                                  r["achieved"]["goal_error_m"]] for r in copied["rows"] if r["achieved"]])
        if parity != COPIED_SHA[case["design"]]:
            raise ValueError("Copied control differs from published servo")
        out["cases"].append(dict(design=case["design"], design_sha256=case["design_sha256"],
                                 copied_parity_sha256=parity, copied=copied, ik=run(arm,case["rows"],"ik")))
    return out


if __name__ == "__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
