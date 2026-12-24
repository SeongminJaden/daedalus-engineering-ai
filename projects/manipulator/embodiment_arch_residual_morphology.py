"""Compare two registered forearms at a common Cartesian origin under frozen residual feedback."""
import json
import math

import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_arch_residual_sequence as seq

prior = seq.prior
bc = prior.source.bc
SHA = "f2d64db49dd475beab96768ce1e3fc52932e77f50089e3b07831b9c9d8ca89bb"
ARCHIVE = seq.ARCHIVE.with_name("embodiment-arch-residual-morphology-v1.json")


def screen(arm, measure, seed_rows, task, limits, payload):
    section = prior.physics.loaded.replay.SCHEDULE.parent.beam.beam.section(arm)
    elbow = next(i for i, joint in enumerate(arm.actuated_joints()) if joint.child == "forearm")
    goal = task["xyz_m"][0]
    original = seed_rows[0]["seed_rad"]
    protocol = seed_rows[0]["ik"]
    rows = []
    for saved in seed_rows:
        seed = saved["seed_rad"]
        checks = {"seed_limits": bool(arm.within_limits(seed, tol=0))}
        row = dict(name=saved["name"], seed_rad=seed, checks=checks, ik=None, static=None,
                   stock=None, joint_delta_norm_rad=None, passes=False)
        rows.append(row)
        if not checks["seed_limits"]:
            continue
        ik = bc.solve_position(arm, goal, seed, protocol["position_tolerance_m"],
                               protocol["output_limits_nm"], protocol["iterations_per_seed"], 2700.)
        q = ik["retarget_q_rad"]
        row["ik"] = ik
        checks.update(position=ik["position_status"] == "reached" and
                      math.dist(forward_kinematics(arm, q).tool_position(), goal) <= protocol["position_tolerance_m"],
                      travel=bool(arm.within_limits(q, tol=0)))
        if not all(checks.values()):
            continue
        load = prior.physics.gravity.static_at(arm, section, elbow, np.array(q), payload)
        pairs = measure(dict(q_rad=q, tick=0))["pairs"]
        row.update(static=load, stock=pairs, joint_delta_norm_rad=math.dist(q, original))
        checks.update(holding=load["torque_nm"] <= limits["torque_cap_nm"],
                      stress=load["stress_pa"] <= limits["stress_limit_pa"],
                      displacement=load["displacement_m"] <= limits["displacement_limit_m"],
                      clearance=len(pairs) == 10 and all(p["status"] == "positive_gap" for p in pairs))
        row["passes"] = all(checks.values())
    return rows


def execute(arm, model, task, starts, measure):
    selected = seq.roster.seeds.select(starts)
    if selected is None:
        return [dict(site=i, deadline_s=i*.5, goal_m=goal, status="blocked_by_initialization",
                     request=None, decision=None, ik=None, run=None)
                for i, goal in enumerate(task["xyz_m"][1:], 1)]
    q = next(r["ik"]["retarget_q_rad"] for r in starts if r["name"] == selected)
    return prior.branch(arm, model, "adapted", task["xyz_m"], q, measure)


def audit():
    pin = prior.source.pinned
    short = pin(seq.ARCHIVE, SHA)
    roster = pin(seq.roster.ARCHIVE, seq.SHA)
    fitted = pin(prior.source.ARCHIVE, prior.SHA)
    registry = pin(prior.source.EVALUATION, prior.source.EVAL_SHA)
    bc.verify(registry)
    task = short["task"]
    if (task != roster["task"] or short["adapted_sha256"] != bc._digest(fitted["model"])
            or short["limits"] != prior.LIMITS or short["payload_kg"] != prior.physics.loaded.MASS):
        raise ValueError("Task, policy or simulation identity mismatch")
    cases = {}
    for label, delta in (("short", -.02), ("nominal", 0.)):
        arm = bc._changed_forearm_length(bc.build_arm(), delta)
        design = bc._digest(arm.model_dump(mode="json"))
        record, = [r for r in registry["rows"] if r["task"] == task and r["forearm_change_m"] == delta]
        if record["design_sha256"] != design:
            raise ValueError("Registered geometry mismatch")
        if label == "short":
            starts = roster["rows"]
            rows = short["branches"]["adapted"]["rows"]
            if short["design_sha256"] != design or short["selected"] != seq.roster.seeds.select(starts):
                raise ValueError("Short control mismatch")
        else:
            measure = prior.physics.schedule.stock_evaluator(arm)
            starts = screen(arm, measure, roster["rows"], task, short["limits"], short["payload_kg"])
            rows = execute(arm, fitted["model"], task, starts, measure)
        cases[label] = dict(design_sha256=design, forearm_change_m=delta, starts=starts,
                            selected=seq.roster.seeds.select(starts), rows=rows,
                            sequence_pass=all(r["status"] == "passed" for r in rows))
    return dict(schema="daedalus.arch_residual_morphology.v1", sources={
        seq.ARCHIVE.name: SHA, seq.roster.ARCHIVE.name: seq.SHA, prior.source.ARCHIVE.name: prior.SHA,
        prior.source.EVALUATION.name: prior.source.EVAL_SHA}, cases=cases, preparation=None,
        **{k: short[k] for k in ("task", "limits", "adapted_sha256", "baseline_sha256", "payload_kg",
                                 "kp", "kd", "periods_per_leg", "plant_hz", "control_hz")})


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2, sort_keys=True, allow_nan=False))
