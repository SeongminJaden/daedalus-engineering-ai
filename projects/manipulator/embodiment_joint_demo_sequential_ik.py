"""Static sequential position-IK comparison on four pinned synthetic servo goal occurrences."""
import hashlib
import json
import math
from pathlib import Path
import tempfile

from core.assembly import forward_kinematics, inverse_kinematics
from . import embodiment_joint_demo_servo as source
from .embodiment_ik import _reach_sphere

SOURCE_SHA = "0950be313186c094d700e45c4a2c70df759e237729661acf8507c63b168d2a7b"
SERVO_SHA = "32b220435b5d9ac49515af92788528f1c9d328b46f416f32872c29d362433f29"
SETTINGS = dict(tolerance_m=.0001, max_iterations=100, damping=.001, step_limit=.2)
TASK = dict(schema="daedalus.authored_static_position_task.v1", task_id="joint-servo-goals-sequential-ik-001",
            provenance="Project-authored synthetic Cartesian comparison using published nominal servo goals",
            permitted_use=["paired_static_position_ik"], split="development", frame="arm_base",
            units="m", goals=[
                [0.5959878616559509, 0.14959304356520756, -0.0477810052615595],
                [0.5959627204424621, 0.1497847053394624, -0.048378831167429234],
                [0.5959367885130309, 0.14997639003111385, -0.04897663887042104],
                [0.5959367885130309, 0.14997639003111385, -0.04897663887042104], None])


def baseline():
    raw = json.dumps(source.fixture(), sort_keys=True, indent=2).encode()
    if hashlib.sha256(raw).hexdigest() != SOURCE_SHA:
        raise ValueError("Changed command fixture")
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "command.json"
        path.write_bytes(raw)
        return source.audit(source.evaluate(path, SOURCE_SHA, TASK["split"]))


def endpoint(arm, q, goal):
    xyz = forward_kinematics(arm, q).tool_position().tolist()
    error = math.dist(xyz, goal)
    return dict(q_rad=list(q), xyz_m=xyz, error_m=error,
                within_limits=bool(arm.within_limits(q, tol=0.)), pass_1mm=error <= source.GOAL_TOL_M)


def study():
    control = baseline()
    samples = control["samples"]
    if [s["design_rows"]["nominal"]["tcp_position_m"] for s in samples] != TASK["goals"]:
        raise ValueError("Cartesian goals differ from registered nominal FK")
    task_sha = source._digest(TASK)
    out = dict(schema="daedalus.joint_demo_sequential_ik.v1", task=TASK, task_sha256=task_sha,
               source_sha256=SOURCE_SHA, parent_servo_sha256=SERVO_SHA, lineage=control["lineage"],
               replay_receipt_sha256=control["replay_receipt_sha256"], solver=SETTINGS,
               score_tolerance_m=source.GOAL_TOL_M, cases=[])
    for name, change in (("short", -.02), ("nominal", 0.), ("long", .02)):
        arm = source._changed_forearm_length(source.build_arm(), change)
        design = source._digest(arm.model_dump(mode="json"))
        seed = samples[0]["design_rows"][name]["q_rad"].copy()
        center, radius = _reach_sphere(arm)
        rows = []
        for sample, goal in zip(samples, TASK["goals"], strict=True):
            src = sample["design_rows"][name]
            if src["design_sha256"] != design:
                raise ValueError("Changed design identity")
            row = dict(sample=src["sample"], pair_id=src["pair_id"], row_id=src["row_id"],
                       time_s=src["time_s"], goal_id=source._digest([task_sha, src["pair_id"], goal]),
                       goal_m=goal, command_q_rad=src["q_rad"], source_status=src["status"],
                       rejected_joints=src["rejected_joints"], seed_q_rad=seed.copy(), copied=None, ik=None)
            rows.append(row)
            if goal is None:
                if src["status"] != "outside_joint_limits":
                    raise ValueError("Missing rejection control")
                row["status"] = "source_rejected"
                continue
            if src["status"] != "projected":
                raise ValueError("Missing registered copied endpoint")
            row["copied"] = endpoint(arm, src["q_rad"], goal)
            excess = math.dist(center, goal) - radius
            row["outer_reach_excess_m"] = excess
            if excess > source.GOAL_TOL_M:
                row.update(status="outside_reach_bound", iterations=0)
                continue
            solution = inverse_kinematics(arm, goal, q0=seed, **SETTINGS)
            actual = endpoint(arm, solution.q.tolist(), goal)
            row.update(ik=actual, iterations=solution.iterations, status="converged" if solution.converged else "unresolved")
            if solution.converged and actual["within_limits"]:
                seed = actual["q_rad"]
        out["cases"].append(dict(design=name, design_sha256=design, rows=rows,
                                 copied_passes=sum(bool(r["copied"] and r["copied"]["pass_1mm"]) for r in rows),
                                 ik_passes=sum(bool(r["ik"] and r["ik"]["within_limits"] and r["ik"]["pass_1mm"]) for r in rows)))
    return out


if __name__ == "__main__":
    print(json.dumps(study(), sort_keys=True, indent=2, allow_nan=False))
