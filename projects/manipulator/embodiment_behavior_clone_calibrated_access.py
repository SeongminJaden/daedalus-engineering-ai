"""Approach and sampled settling at the two statically calibrated mass extremes."""
from concurrent.futures import ProcessPoolExecutor
import json

import numpy as np
from core.assembly import forward_kinematics, position_jacobian
from . import embodiment_behavior_clone_payload_bracket as bracket

fb = bracket.fb
SOURCE = "embodiment-behavior-clone-payload-bounds-v1.json"
SOURCE_SHA = "51aeea42f49b9e8827c9fdb99e9d0ea9fd83e308c80a518da6da469b284d216c"


def check_hold(arm, target, trial):
    case = trial["loaded"]
    hold = case["hold"]
    if hold is None or hold["failure"] is not None:
        if "release_state" in case:
            raise ValueError("Failed phase cannot release")
        return dict(eligible=False)
    trace = hold["trace"]
    # The inclusive 250 ms observation window spans 13 samples at 48 Hz.
    valid = [s["position_norm_m"] <= .0005 and s["speed_m_s"] <= .001 for s in trace]
    first = next((t for t in range(12,len(valid)) if all(valid[t-12:t+1])), None)
    q,v = [np.array(trial["last_state"][k]) for k in ("q_rad","v_rad_s")]
    error = np.linalg.norm(forward_kinematics(arm,q).tool_position()-forward_kinematics(arm,target).tool_position())
    speed = np.linalg.norm(position_jacobian(arm,q)@v)
    eligible = first is not None
    if (eligible != (hold["termination"] == "confirmed") or eligible != ("release_state" in case)
        or (eligible and (first != len(valid)-1 or trial["last_state"] != case["release_state"]))
        or not np.allclose([error,speed],[trace[-1]["position_norm_m"],trace[-1]["speed_m_s"]],atol=1e-13,rtol=0)):
        raise ValueError("Inconsistent release evidence")
    return dict(eligible=eligible,first_confirmed_tick=first,terminal_position_error_m=float(error),
                terminal_speed_m_s=float(speed))


def study():
    calibration = fb.dynamics.load(SOURCE,SOURCE_SHA)
    bracket_sha = calibration["source_sha256"]["bracket"]
    archive = fb.dynamics.load("embodiment-behavior-clone-payload-bracket-v1.json",bracket_sha)
    arm_inputs = bracket.model.source.matched.inputs()
    if arm_inputs[-1] != calibration["plant_sha256"] or archive["plant_sha256"] != arm_inputs[-1]:
        raise ValueError("Changed development plant")
    masses = calibration["proposed_controller_masses_kg"]
    if masses != [r["fit"]["strongest_channel_estimate_kg"] for r in calibration["extreme_readings"]]:
        raise ValueError("Mass input differs from sensor-error witness")
    access = fb.dynamics.load(bracket.loaded.settle.replay.SOURCE,bracket.loaded.settle.replay.SOURCE_SHA)
    target = access["routes"]["direct"]["knots_rad"][-1]
    with ProcessPoolExecutor(max_workers=2) as pool:
        rows = dict(zip(("low","high"),pool.map(bracket.run,masses),strict=True))
    for row in rows.values():
        row["verification"] = check_hold(arm_inputs[-2],target,row)
    return fb.bc.seal(dict(schema="daedalus.bc_calibrated_access.v1",source_sha256=SOURCE_SHA,
        comparator_sha256=bracket_sha, plant_sha256=arm_inputs[-1],plant_payload_kg=.25,
        plant_hz=192,controller_hz=48,approach_ticks=96,hold_budget_ticks=72,cases=rows,
        matched_control=archive["cases"]["250g"]["summary"],
        scope="Two fixed estimates generated from synthetic bounded torque readings. Known initial posture, "
              "TCP point load, rigid midpoint plant. Sampled clearance and 13-sample dwell check. "
              "Downstream tasks and intermediate estimates untested."))


if __name__ == "__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
