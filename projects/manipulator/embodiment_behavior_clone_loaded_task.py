"""Continue the compensated 250 g approach through the development task."""
from functools import partial
import json

import numpy as np
from core.assembly import forward_kinematics
from scipy.spatial.transform import Rotation

from . import embodiment_behavior_clone_compensated_access as previous

loaded = previous.loaded
fb, model, settle = loaded.fb, loaded.model, loaded.settle
prior = settle.replay.prior
SOURCE = "embodiment-behavior-clone-compensated-access-v1.json"
SOURCE_SHA = "3f60b3948ccadd0da4dab441729fb934bfd5ff9a9a216cf9491f2c2ffa44106d"


def release(source):
    row = source["rows"]["matched_192"]
    case = row["loaded"]
    if (row["plant_hz"] != 192 or source["controller_hz"] != 48 or
            source["plant_payload_kg"] != .25 or row["controller_payload_kg"] != .25 or
            case["hold"]["termination"] != "confirmed" or not case["hold"]["dwell"]["ever_qualified"]):
        raise ValueError("Expected a confirmed matched-payload release")
    return tuple(np.array(case["release_state"][k]) for k in ("q_rad", "v_rad_s"))


def run_task(state, controller_mass_kg, plant_key, *, installed_arm=None):
    pose = fb.dynamics.load(prior.SOURCE, prior.SOURCE_SHA)
    targets = fb.dynamics.load(prior.replay.SOURCE, pose["position_archive_sha256"])
    _, _, pair, _, _, arm, key = model.source.matched.inputs()
    if installed_arm is not None:
        arm = installed_arm
    if not pose["passes"] or key != pose["plant_sha256"] or fb.bc._digest(arm.model_dump(mode="json")) != plant_key:
        raise ValueError("Changed plant or unqualified task")
    original = np.array([k["q_rad"] for k in pair["policies"]["learned"]["knots"]])
    full = np.array([k["q_rad"] for k in pose["pose_knots"]])
    goals = np.array([r["world_task_goal_m"] for r in targets["rows"]])
    delta = model.yaw_delta(arm.link("base_column"), model.source.DENSITY)
    solve = partial(loaded.payload.acceleration, delta=delta, payload_kg=.25)
    refs = [fb.reference(full, tick) for tick in range(73)]
    end, task = loaded.simulate(arm, state, refs, delta, solve, original[0], steps=4,
                                controller_payload_kg=controller_mass_kg, record_poses=True)
    poses = task["control_tick_q_rad"]
    task.update(prior.replay.score(arm, poses, original, full, goals))
    for i, knot in enumerate(task["knot_errors"]):
        rotation = forward_kinematics(arm, poses[i*24]).tool[:3, :3]
        knot["rotation_error_rad"] = float(Rotation.from_matrix(rotation @ np.array(pose["pose_knots"][i]["world_rotation"]).T).magnitude())
    complete = task["termination"] == "complete"
    task["fixed_goal_error_m"] = task["knot_errors"][-1]["task_error_m"] if complete else None
    task["commanded_path_tracking_rms_m"] = task["tracking_rms_m"]
    task["knot_checks"] = settle.knot_checks(task["knot_errors"])
    task["checks"] = dict(completed=complete, actuator=task["clipped_updates"]==0,
                          tracking=complete and task["tracking_rms_m"]<=fb.GOAL_TOL_M,
                          endpoint=complete and task["fixed_goal_error_m"]<=fb.GOAL_TOL_M,
                          clearance=task["clearance"]["observed_sampled_pass"])
    return dict(q_rad=end[0].tolist(), v_rad_s=end[1].tolist()), task


def study():
    source = fb.dynamics.load(SOURCE, SOURCE_SHA)
    key = source["plant_sha256"]
    last_state, task = run_task(release(source), .25, key)
    baseline = fb.dynamics.load(loaded.matched.SOURCE, loaded.matched.SOURCE_SHA)["rates_hz"]["192"]["settled_task"]
    return fb.bc.seal(dict(schema="daedalus.bc_loaded_task.v1", source_sha256=SOURCE_SHA,
        unloaded_sha256=loaded.matched.SOURCE_SHA, pose_sha256=prior.SOURCE_SHA, plant_sha256=key,
        plant_hz=192, controller_hz=48, payload_kg=.25,
        initial_state=source["rows"]["matched_192"]["loaded"]["release_state"],
        last_state=last_state, task=task, unloaded=baseline,
        loaded_minus_unloaded=prior.difference(task, baseline),
        scope="Synthetic 72-update rigid task following each condition's own confirmed hold. Point mass at TCP "
              "in both controller and plant. Four 1 mm position gates. Orientation is diagnostic. "
              "Outer-box clearances sampled at 48 Hz; no contact forces, flexible dynamics or hardware trials."))


if __name__ == "__main__":
    print(json.dumps(study(), sort_keys=True, indent=2, allow_nan=False))
