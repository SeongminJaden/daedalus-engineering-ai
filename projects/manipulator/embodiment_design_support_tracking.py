"""Replay saved design-specific policy endpoints from their common synthetic seed."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_clone_gain_tracking_beam as beam
from . import embodiment_design_support_expansion as source

SOURCE_SHA = "2a8726885979aa496b86b719d096fca6e5a0add2a398afd40817c2b895809975"
CAP_NM = 4.


def reference(seed, endpoint):
    if source.digest(endpoint["ik"]["q_rad"]) != endpoint["mechanics"]["q_sha256"]:
        raise ValueError("Saved IK and scored endpoint differ")
    samples = []
    for i in range(9):
        q, v, a = beam.tracking.prior.state(np.array(seed), np.array(endpoint["ik"]["q_rad"]), i/8, .25)
        samples.append(dict(time_s=i/32, q_rad=q.tolist(), qd_rad_s=v.tolist(), qdd_rad_s2=a.tolist()))
    return dict(seed_q_rad=seed, samples=samples)


def execute(arm, seed, goal, command, endpoint, limits):
    if command is None:
        if endpoint is not None:
            raise ValueError("Absent command has a scored endpoint")
        return dict(status="abstained", run=None)
    if endpoint is None or endpoint["mechanics"] is None:
        return dict(status="no_scored_endpoint", run=None)
    motion = reference(seed, endpoint)
    rigid = beam.tracking.replay(arm, motion, goal, CAP_NM)
    structural = beam.evaluate(arm, rigid, limits["peak_root_stress_pa"], limits["peak_tip_displacement_m"])
    return dict(status=structural["status"], reference_sha256=source.digest(motion),
                static_goal_error_m=endpoint["ik"]["goal_error_m"], run=dict(rigid=rigid, beam=structural))


def study(path):
    raw = Path(path).read_bytes()
    if hashlib.sha256(raw).hexdigest() != SOURCE_SHA:
        raise ValueError("Unexpected support expansion report")
    parent = json.loads(raw)
    seed = parent["seed_q_rad"]
    results = []
    changes = dict(source.static.source.stations.DESIGNS)
    for row in parent["rows"]:
        arm = source.panel.prior._changed_forearm_length(source.panel.prior.build_arm(), changes[row["design"]])
        design_sha = source.digest(arm.model_dump(mode="json"))
        if design_sha != row["model"]["design_sha256"] or source.digest(row["model"]) != row["model_sha256"]:
            raise ValueError("Design or fitted model identity changed")
        for site in row["tests"]:
            request = site["request"]
            goal = site["goal_m"]
            if not np.array_equal(forward_kinematics(arm,seed).tool_position(), request["tool_xyz"]) or goal != request["goal_xyz"]:
                raise ValueError("Archived start or goal mismatch")
            issued = site["baseline_gate"]["clone_response"]
            for method, command in (("baseline",issued["command_target_xyz_m"] if issued else None),
                                    ("adapted",site["adapted_gate"]["command_m"])):
                result = execute(arm, seed, goal, command, site[method], parent["static_limits"])
                results.append(dict(design=row["design"],design_sha256=design_sha,method=method,
                                    model_sha256=row["model_sha256"] if method=="adapted" else parent["baseline_contract"]["checkpoint_sha256"],
                                    request_sha256=request["request_sha256"],goal_m=goal, command_m=command, **result))
    return dict(schema="daedalus.design_support_tracking.v1", source_sha256=SOURCE_SHA,
                training_file_sha256=parent["training_file_sha256"], test_goals_sha256=parent["test_goals_sha256"],
                split=parent["test_split"],seed_q_rad=seed, duration_s=.25,controller_hz=32,plant_hz=256,
                payload_kg=0.,cap_nm=CAP_NM,stress_limit_pa=parent["static_limits"]["peak_root_stress_pa"],
                tip_displacement_limit_m=parent["static_limits"]["peak_tip_displacement_m"],
                goal_limit_m=parent["goal_limit_m"], results=results)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("support_report")
    print(json.dumps(study(parser.parse_args().support_report),sort_keys=True,indent=2,allow_nan=False))
