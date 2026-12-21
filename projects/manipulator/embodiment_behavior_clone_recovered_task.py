"""Compare the corrected release with matched thin-arm task tracking and cycle time."""
import json
import numpy as np
from . import embodiment_behavior_clone_thin_recovery as recovery

fb, thin = recovery.fb, recovery.prior.previous
SOURCE = "embodiment-behavior-clone-thin-recovery-v1.json"
SOURCE_SHA = "0dc29ad202857b0db418bef3e227a92c33deee894061e5c4ffda436105114735"
CONTROL = "embodiment-behavior-clone-thin-task-v1.json"
CONTROL_SHA = "b33cd62b144c919b689fa92bd0f1068a11e2d66c7229c3e794d24682cc588ceb"


def clock(approach, first_hold, recovery_hold, task):
    phases = dict(approach=approach["trace"][-1]["tick"], first_hold=first_hold["trace"][-1]["tick"],
                  recovery=0 if recovery_hold is None else recovery_hold["trace"][-1]["tick"],
                  task=task["trace"][-1]["tick"])
    ticks = sum(phases.values())
    return dict(phase_ticks=phases,observed_ticks=ticks,completed_cycle_s=ticks/48 if task["termination"]=="complete" else None)


def study():
    src = fb.dynamics.load(SOURCE,SOURCE_SHA)
    stale = fb.dynamics.load(recovery.SOURCE,src["source_sha256"])
    control = fb.dynamics.load(CONTROL,CONTROL_SHA)
    access = fb.dynamics.load(thin.SOURCE,control["source_sha256"])
    plant = thin.access.geometry(thin.access.loaded.model.source.matched.inputs()[-2],access["sections"])
    case = src["cases"]["corrected"]
    key = control["plant_sha256"]
    if (case["controller_sha256"] != key or src["plant_sha256"] != key or
        stale["source_sha256"] != control["source_sha256"] or src["initial_state"] != stale["stale"]["last_state"] or
        not thin.access.tare.access.check_hold(plant,access["goal_q_rad"],case)["eligible"]):
        raise ValueError("Unverified corrected release or incompatible comparator")
    initial = case["loaded"]["release_state"]
    state = tuple(np.array(initial[k]) for k in ("q_rad","v_rad_s"))
    last, task = thin.matched.control.run_task(state,.25,key,installed_arm=plant)
    old,matched = stale["stale"]["loaded"],access["thin"]["loaded"]
    corrected_time = clock(old["approach"],old["hold"],case["loaded"]["hold"],task)
    matched_time = clock(matched["approach"],matched["hold"],None,control["task"])
    return fb.bc.seal(dict(schema="daedalus.bc_recovered_task.v1",source_sha256=SOURCE_SHA,
        matched_task_sha256=CONTROL_SHA,pose_sha256=control["pose_sha256"],plant_sha256=key,controller_sha256=key,
        plant_payload_kg=.25,controller_payload_kg=.25,plant_hz=192,controller_hz=48,
        initial_state=initial,last_state=last,task=task,original_termination=old["hold"]["termination"],
        corrected_cycle=corrected_time,matched_cycle=matched_time,
        recovered_minus_matched=thin.matched.control.prior.difference(task,control["task"]),
        scope="One synthetic rigid task from a corrected controller's confirmed release. Cycle begins at "
              "the approach start and includes the original failed hold. The model change consumes zero "
              "simulated time. Clearance is sampled and hardware intervention latency is unmeasured."))


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
