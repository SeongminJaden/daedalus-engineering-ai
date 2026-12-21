"""Aligned feedback tracking for the fixed-workpiece full-pose joint targets."""
from concurrent.futures import ProcessPoolExecutor
from functools import partial
import json

import numpy as np
from core.assembly import forward_kinematics
from scipy.spatial.transform import Rotation
from . import embodiment_behavior_clone_fixed_replay as replay

fb, model = replay.fb, replay.model
SOURCE = "embodiment-behavior-clone-fixed-pose-v1.json"
SOURCE_SHA = "88e48aa1b41e194c0b99d1bc8a0dfe11f0f2d0057e8a49586f0f006b29d4bf60"
CONTROL = "embodiment-behavior-clone-fixed-replay-v1.json"
CONTROL_SHA = "507b244e8f87f2b3604a078c07a6e528bf12775f858f3c08b66e3b0fd16d7027"
FIELDS = ("fixed_goal_error_m", "original_world_reference_rms_m", "commanded_path_tracking_rms_m",
          "max_angle_vs_original_reference_rad", "final_angle_vs_original_reference_rad",
          "max_angle_vs_command_rad", "requested_headroom_nm", "clipped_updates")


def run(steps):
    pose = fb.dynamics.load(SOURCE,SOURCE_SHA)
    targets = fb.dynamics.load(replay.SOURCE,replay.SOURCE_SHA)
    _,_,pair,_,_,arm,key = model.source.matched.inputs()
    knots = pair["policies"]["learned"]["knots"]
    digest = fb.bc._digest([pair["design_sha256"],pair["task_id"],"learned",knots])
    if (not pose["passes"] or key!=pose["plant_sha256"] or pose["original_trajectory_sha256"]!=digest
        or pose["position_archive_sha256"]!=replay.SOURCE_SHA or pose["source_sha256"]!=CONTROL_SHA):
        raise ValueError("Changed plant, command, pose qualification or control")
    original = np.array([k["q_rad"] for k in knots])
    full = np.array([row["q_rad"] for row in pose["pose_knots"]])
    goals = np.array([row["world_task_goal_m"] for row in targets["rows"]])
    delta = model.yaw_delta(arm.link("base_column"),model.source.DENSITY)
    states = []
    def request(arm,q,v,a,gravity_model):
        states.append(q.copy())
        return model.torque(arm,q,v,a,gravity_model,delta=delta)
    trial = fb.simulate(arm,full,goals[-1]-replay.previous.SHIFT,steps,integrator="explicit_midpoint",
                        plant_acceleration=partial(model.acceleration,delta=delta),controller_torque=request)
    if trial["final_q_rad"] is not None:
        states.append(np.array(trial["final_q_rad"]))
    metrics = replay.score(arm,states,original,full,goals)
    for r in metrics["knot_errors"]:
        tick = round(r["time_s"]*fb.HZ)
        actual = forward_kinematics(arm,states[tick]).tool[:3,:3]
        rot = np.asarray(pose["pose_knots"][tick//24]["world_rotation"])
        r["rotation_error_rad"] = float(Rotation.from_matrix(rot@actual.T).magnitude())
    fixed = metrics["knot_errors"][-1]["task_error_m"] if trial["checks"]["completed"] else None
    if fixed is not None and not np.isclose(fixed,trial["endpoint_goal_error_m"],atol=1e-14,rtol=0):
        raise ValueError("Inconsistent raised-base and fixed-world endpoint scores")
    return dict(termination=trial["termination"],checks=trial["checks"],passes=trial["passes"],
                fixed_goal_error_m=fixed,commanded_path_tracking_rms_m=trial["tracking_rms_m"],
                requested_headroom_nm=trial["requested_margin_nm"],clipped_updates=trial["clipped_updates"],
                control_tick_q_rad=[q.tolist() for q in states],**metrics)


def difference(a,b):
    return {k:None if a[k] is None or b[k] is None else a[k]-b[k] for k in FIELDS}


def study():
    control = fb.dynamics.load(CONTROL,CONTROL_SHA)
    with ProcessPoolExecutor(max_workers=2) as pool:
        full = dict(zip(("192","384"),pool.map(run,(4,8)),strict=True))
    rates = {}
    for hz,row in full.items():
        old = control["rates_hz"][hz]["retargeted"]
        rates[hz] = dict(full_pose=row,position_only=old,full_minus_position_only=difference(row,old))
    return fb.bc.seal(dict(schema="daedalus.bc_fixed_pose_replay.v1",source_sha256=SOURCE_SHA,
        position_only_source_sha256=CONTROL_SHA,rates_hz=rates,full_pose_384_minus_192=difference(full["384"],full["192"]),
        controller_hz=fb.HZ,scope="Known-state feedback at rest from the first solved knot, on the unloaded "
        "raised and aligned arm. Identical 48 Hz controller, gains, torque limits and independent world goals. "
        "Task position and tracking have 1 mm gates. Angular errors are measured against original world "
        "reference rotations without an added dynamic angular gate. Joint states are recorded at control "
        "ticks only. Initial access, contact, actual swept clearance and hardware remain unassessed."))


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
