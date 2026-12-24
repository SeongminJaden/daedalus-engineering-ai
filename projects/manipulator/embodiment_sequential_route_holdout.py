"""Pair two frozen short-arm policies on two predeclared synthetic evaluation routes."""
import argparse
import json
from pathlib import Path

import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_sequential_augmentation as parent
from . import embodiment_sequential_policy_bundle as bundle

# Absolute base-frame metres, authored before either policy was queried.
ROUTES = {
    "raise_and_return": ((.520, .165, .001), (.515, .170, -.003)),
    "lateral_approach": ((.495, .150, .008), (.503, .142, .011)),
}
seq = parent.sequential
source = parent.source


def check_split(routes, forbidden):
    goals = [goal for route in routes.values() for goal in route]
    if len(set(goals)) != len(goals) or set(goals) & forbidden:
        raise ValueError("Duplicate evaluation goal or overlap with earlier examples")


def evaluate(arm, goals, issue, support):
    q, v = list(seq.transfer.SEED), [0.] * 6
    rows = []
    for index, goal in enumerate(goals):
        row = dict(index=index, goal_m=goal, deadline_s=.625*(index+1),
                   request=None, gate=None, ik=None, run=None, beam=None,
                   status="blocked_by_prior_waypoint")
        prior_pass = not rows or rows[-1]["status"] == "pass"
        rows.append(row)
        if not prior_pass:
            continue
        xyz = forward_kinematics(arm, q).tool_position().tolist()
        request = source.gate.adapter.make_request(xyz, list(goal))
        if any(np.array_equal(np.subtract(goal, xyz), delta) for delta in support):
            raise ValueError("Evaluation displacement occurred in training")
        gate = issue(request)
        row.update(start_q_rad=q, start_qd_rad_s=v, request=request, gate=gate, status="abstained")
        if gate["command_m"] is None:
            continue
        ik = source.panel.prior.retarget(arm, q, gate["command_m"], goal)
        row.update(ik=ik, status="ik_unavailable")
        if ik["status"] != "converged" or not ik["within_limits"]:
            continue
        run = seq.leg(arm, q, v, ik["q_rad"], goal)
        beam = seq.schedule.parent.beam.evaluate(arm, run, source.CAPS["peak_root_stress_pa"],
                                                  source.CAPS["peak_tip_displacement_m"])
        row.update(run={k: value for k, value in run.items() if k != "trace"},
                   trace_sha256=source.digest(run["trace"]),
                   beam={k: value for k, value in beam.items() if k != "samples"},
                   beam_samples_sha256=source.digest(beam["samples"]),
                   status=beam["status"] if run["completed"] else "stopped")
        if row["status"] == "pass":
            q, v = run["trace"][-1]["q_rad"], run["trace"][-1]["qd_rad_s"]
            row.update(end_q_rad=q, end_qd_rad_s=v)
    return dict(rows=rows, task_pass=all(r["status"] == "pass" for r in rows))


def study(fit_path, augmentation_path):
    fit = bundle.pinned(fit_path, seq.FIT_SHA)
    aug = bundle.pinned(augmentation_path, bundle.REPORT_SHA)
    train = bundle.pinned(source.gate.data/source.bc.TRAIN, aug["training_file_sha256"])
    record = next(r for r in fit["rows"] if r["design"] == "short")
    original = record["model"]
    policy = bundle.FrozenPolicy()
    arm = source.panel.prior._changed_forearm_length(source.panel.prior.build_arm(), -.02)
    design = source.digest(arm.model_dump(mode="json"))
    if (design != policy.design_sha256 or design != original["design_sha256"]
        or source.digest(original) != aug["model"]["parent_model_sha256"]):
        raise ValueError("Design or frozen policy mismatch")
    training = [s for ep in train["episodes"] for s in ep["samples"]] + record["training_records"] + aug["extra_training"]
    check_split(ROUTES, {tuple(r["goal_xyz"]) for r in training} | set(parent.GOALS)
                | set(seq.GOALS) | set(source.TEST_GOALS) | set(seq.transfer.GOALS))
    results = []
    for name, goals in ROUTES.items():
        for method, model_sha, issue in (
            ("original", source.digest(original), lambda r: source.issue(original, r, design)),
            ("augmented", bundle.MODEL_SHA, lambda r: policy.issue(design, r["tool_xyz"], r["goal_xyz"])),
        ):
            results.append(dict(route=name, method=method, model_sha256=model_sha,
                                **evaluate(arm, goals, issue, aug["model"]["support"])))
    return dict(schema="daedalus.sequential_route_holdout.v1", split="authored_synthetic_evaluation_only",
                routes=ROUTES, routes_sha256=source.digest(ROUTES), seed_q_rad=seq.transfer.SEED,
                design_sha256=design, bundle_sha256=bundle.BUNDLE_SHA, fit_sha256=seq.FIT_SHA,
                augmentation_sha256=bundle.REPORT_SHA, training_file_sha256=aug["training_file_sha256"],
                protocol=dict(control_hz=32, plant_hz=256, duration_per_leg_s=.625, torque_cap_nm=4,
                              payload_kg=0, goal_limit_m=.001, stress_limit_pa=1e5, displacement_limit_m=.5e-6),
                cases=results)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("fit_report", type=Path)
    cli.add_argument("augmentation_report", type=Path)
    args = cli.parse_args()
    print(json.dumps(study(args.fit_report, args.augmentation_report), sort_keys=True, indent=2, allow_nan=False))
