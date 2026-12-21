"""Score retargeted and original joint commands against the original fixed workpiece."""
from concurrent.futures import ProcessPoolExecutor
from functools import partial
import json

import numpy as np
from core.assembly import forward_kinematics
from scipy.spatial.transform import Rotation

from . import embodiment_behavior_clone_base_retarget as previous

fb, model = previous.fb, previous.replay
SOURCE = "embodiment-behavior-clone-base-retarget-v1.json"
SOURCE_SHA = "c11d5c3656a50983dd5a6c8e7db72ef0b5f49c4406795a865a4d68067a6f3303"


def score(arm, states, original, commanded, goals):
    path_error, orientation_change, orientation_tracking, knot_errors = [], [], [], []
    for tick, q in enumerate(states):
        original_pose = forward_kinematics(arm,fb.reference(original,tick)[0]).tool
        command_pose = forward_kinematics(arm,fb.reference(commanded,tick)[0]).tool
        actual = forward_kinematics(arm,q).tool
        world = actual[:3,3]+previous.SHIFT
        path_error.append(float(np.linalg.norm(world-original_pose[:3,3])))
        orientation_change.append(float(Rotation.from_matrix(actual[:3,:3]@original_pose[:3,:3].T).magnitude()))
        orientation_tracking.append(float(Rotation.from_matrix(actual[:3,:3]@command_pose[:3,:3].T).magnitude()))
        if tick%24==0:
            delta = world-goals[tick//24]
            knot_errors.append(dict(time_s=tick/fb.HZ, task_residual_world_m=delta.tolist(),
                                    task_error_m=float(np.linalg.norm(delta))))
    return dict(original_world_reference_rms_m=float(np.sqrt(np.mean(np.square(path_error)))),
                max_angle_vs_original_reference_rad=max(orientation_change),
                final_angle_vs_original_reference_rad=orientation_change[-1] if len(states)==73 else None,
                max_angle_vs_command_rad=max(orientation_tracking), knot_errors=knot_errors)


def run(steps):
    src = fb.dynamics.load(SOURCE,SOURCE_SHA)
    baseline = fb.dynamics.load(previous.SOURCE,previous.SOURCE_SHA)
    _,_,pair,_,_,arm,key = model.source.matched.inputs()
    knots = pair["policies"]["learned"]["knots"]
    digest = fb.bc._digest([pair["design_sha256"],pair["task_id"],"learned",knots])
    if (src["source_sha256"]!=previous.SOURCE_SHA or src["plant_sha256"]!=key or
        src["trajectory_sha256"]!=digest or not src["passes"] or src["lift_m"]!=previous.SHIFT[1]):
        raise ValueError("Changed retarget inputs or failed qualification")
    goals = np.array([r["world_task_goal_m"] for r in src["rows"]])
    original = np.array([k["q_rad"] for k in knots])
    delta = model.yaw_delta(arm.link("base_column"),model.source.DENSITY)
    rows = {}
    for name, target in (("original",original),("retargeted",np.array([r["ik"]["retarget_q_rad"] for r in src["rows"]]))):
        states = []
        def request(arm,q,v,a,gravity_model):
            states.append(q.copy())
            return model.torque(arm,q,v,a,gravity_model,delta=delta)
        # Scoring the original run against its old goal first permits exact replay verification.
        local_goal = goals[-1] if name=="original" else goals[-1]-previous.SHIFT
        trial = fb.simulate(arm,target,local_goal,steps,integrator="explicit_midpoint",
                            plant_acceleration=partial(model.acceleration,delta=delta),controller_torque=request)
        if name=="original":
            archived = baseline["cases"]["aligned_matched"][(4,8).index(steps)]
            if trial!={k:v for k,v in archived.items() if k!="world_endpoint"}:
                raise ValueError("Original joint control differs from its archived replay")
        if trial["final_q_rad"] is not None:
            states.append(trial["final_q_rad"])
        metrics = score(arm,states,original,target,goals)
        endpoint = metrics["knot_errors"][-1]["task_error_m"] if trial["checks"]["completed"] else None
        checks = dict(trial["checks"],endpoint=endpoint is not None and endpoint<=fb.GOAL_TOL_M)
        rows[name] = dict(termination=trial["termination"],fixed_goal_error_m=endpoint,
            commanded_path_tracking_rms_m=trial["tracking_rms_m"],requested_headroom_nm=trial["requested_margin_nm"],
            clipped_updates=trial["clipped_updates"],checks=checks,passes=all(checks.values()),**metrics)
    return rows


def study():
    with ProcessPoolExecutor(max_workers=2) as pool:
        rates = dict(zip(("192","384"),pool.map(run,(4,8)),strict=True))
    changes = {}
    for name in ("original","retargeted"):
        a,b = [rates[k][name]["fixed_goal_error_m"] for k in ("192","384")]
        changes[name] = None if a is None or b is None else (b-a)*1e6
    return fb.bc.seal(dict(schema="daedalus.bc_fixed_replay.v1",source_sha256=SOURCE_SHA,
        matched_source_sha256=previous.SOURCE_SHA, rates_hz=rates,endpoint_refinement_change_um=changes,
        original_replay_verified=True,control_hz=fb.HZ,position_task_limit_m=fb.GOAL_TOL_M,
        scope="Unloaded closed-loop replay starts at rest at each trajectory's own first knot. All scores "
              "use the fixed workpiece frame. Own-path tracking is measured against the commanded quintic; "
              "the original-world comparison uses unraised original FK at each control tick. The independent "
              "task supplies positions at four knots only. Orientation differences are diagnostic. "
              "No approach to the retargeted start, contact, actual-motion clearance or hardware test."))


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
