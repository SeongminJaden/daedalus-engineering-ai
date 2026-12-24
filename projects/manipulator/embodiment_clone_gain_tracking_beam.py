"""Evaluate equivalent-static beam demand at archived achieved servo boundaries."""
import argparse
import hashlib
import json
import math
from pathlib import Path

import numpy as np
from physics.dynamics.forward import forward_dynamics
from . import embodiment_clone_gain_quintic_tracking as tracking

SOURCE_SHA = "7180b1d3861b84b4dca348f57e28980b59c8e379b0b83f554ae4dca05db5d411"
beam = tracking.prior.static.beam
design = tracking.prior.static.source.panel.prior


def evaluate(arm, run, stress_limit, displacement_limit):
    section = beam.section(arm)
    elbow = next(i for i, joint in enumerate(arm.actuated_joints()) if joint.child == "forearm")
    samples = []
    trace = run["trace"]
    for i, state in enumerate(trace):
        q = np.asarray(state["q_rad"])
        velocity = np.asarray(state["qd_rad_s"])
        for side, command_index in (("left", i - 1), ("right", i)):
            if command_index < 0 or trace[command_index]["command"] is None:
                continue
            torque = np.asarray(trace[command_index]["command"]["applied_nm"])
            acceleration = forward_dynamics(arm, q, velocity, torque, 2700.)
            response = beam.response(arm, section, (q, velocity, acceleration), 0., torque, elbow)
            samples.append(dict(tick=i, time_s=state["time_s"], side=side, torque_tick=command_index,
                                applied_nm=torque.tolist(), acceleration_rad_s2=acceleration.tolist(),
                                stress_pa=response["peak_stress_pa"], displacement_m=response["tip_displacement_m"],
                                elbow_projection_error_nm=response["elbow_projection_error_nm"]))
    peaks = {key: max(samples, key=lambda s: s[key]) if samples else None
             for key in ("stress_pa", "displacement_m")}
    checks = {"tracking": run["goal_pass"]}
    for key, limit in (("stress_pa", stress_limit), ("displacement_m", displacement_limit)):
        checks[key] = peaks[key][key] <= limit if run["completed"] and peaks[key] and limit is not None else None
    status = ("unassessed" if not run["completed"] or None in checks.values()
              else "pass" if all(checks.values()) else "fail")
    return dict(cap_nm=run["cap_nm"], stop=run["stop"], completed=run["completed"],
                terminal_error_m=run["terminal_task_error_m"], clipped_commands=run["clipped_commands"],
                samples=samples, peaks=peaks, checks=checks, status=status)


def study(path, stress_limit=None, displacement_limit=None):
    for value in (stress_limit, displacement_limit):
        if value is not None and (not math.isfinite(value) or value < 0):
            raise ValueError("Limits must be finite and nonnegative")
    raw = Path(path).read_bytes()
    if hashlib.sha256(raw).hexdigest() != SOURCE_SHA:
        raise ValueError("Tracking archive hash mismatch")
    parent = json.loads(raw)
    arms = {name: design._changed_forearm_length(design.build_arm(), delta)
            for name, delta in tracking.prior.static.source.stations.DESIGNS}
    rows = []
    for case in parent["cases"]:
        arm = arms[case["design"]]
        if design._digest(arm.model_dump(mode="json")) != case["design_sha256"]:
            raise ValueError("Tracking plant identity mismatch")
        row = {key: value for key, value in case.items() if key != "results"}
        row["results"] = None if case["results"] is None else [
            evaluate(arm, run, stress_limit, displacement_limit) for run in case["results"]]
        rows.append(row)
    return dict(schema="daedalus.clone_gain_tracking_beam.v1", tracking_sha256=SOURCE_SHA,
                lineage={k: parent[k] for k in ("source_sha256", "policy_sha256", "adapter_sha256",
                         "checkpoint_sha256", "split", "anchor", "station", "goal_m", "goal_tolerance_m")},
                limits=dict(stress_pa=stress_limit, displacement_m=displacement_limit), cases=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tracking_archive")
    parser.add_argument("--stress-pa", type=float)
    parser.add_argument("--displacement-m", type=float)
    args = parser.parse_args()
    print(json.dumps(study(args.tracking_archive, args.stress_pa, args.displacement_m),
                     indent=2, sort_keys=True, allow_nan=False))
