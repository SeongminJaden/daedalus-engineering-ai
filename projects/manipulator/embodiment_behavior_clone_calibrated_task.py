"""Replay both calibrated releases using their own fixed controller mass estimates."""
from concurrent.futures import ProcessPoolExecutor
import json
import numpy as np
from . import embodiment_behavior_clone_loaded_task as control

fb = control.fb
SOURCE = "embodiment-behavior-clone-calibrated-access-v1.json"
SOURCE_SHA = "fc728a5153d2afad9a999ddcc8bcc8a20fdf0feeed9ff89ddb2445d4dbceb97a"
CONTROL = "embodiment-behavior-clone-loaded-task-v1.json"
CONTROL_SHA = "05b6b95f75cc6ef92555aec225d3013af8c86f2c78462eb44ce694f8b2b35eb1"


def run(label):
    access = fb.dynamics.load(SOURCE, SOURCE_SHA)
    exact = fb.dynamics.load(CONTROL, CONTROL_SHA)
    row = access["cases"][label]
    if (access["plant_sha256"] != exact["plant_sha256"] or access["plant_payload_kg"] != exact["payload_kg"]
        or access["controller_hz"] != 48 or row["plant_hz"] != 192):
        raise ValueError("Incompatible reference or plant")
    if not row["verification"]["eligible"]:
        return dict(status="unreached",task=None)
    initial = row["loaded"]["release_state"]
    if initial != row["last_state"] or row["loaded"]["hold"]["termination"] != "confirmed":
        raise ValueError("Release mismatch")
    mass = row["controller_payload_kg"]
    state = tuple(np.array(initial[k]) for k in ("q_rad","v_rad_s"))
    last, task = control.run_task(state,mass,access["plant_sha256"])
    return dict(status=task["termination"],controller_payload_kg=mass,initial_state=initial,
                last_state=last,task=task,minus_exact=control.prior.difference(task,exact["task"]))


def study():
    with ProcessPoolExecutor(max_workers=2) as pool:
        cases = dict(zip(("low","high"),pool.map(run,("low","high")),strict=True))
    return fb.bc.seal(dict(schema="daedalus.bc_calibrated_task.v1",source_sha256=SOURCE_SHA,
        exact_control_sha256=CONTROL_SHA,plant_payload_kg=.25,controller_hz=48,plant_hz=192,
        cases=cases,scope="Continuous state handoff on the rigid development plant. Four sampled 1 mm "
        "position checks. Orientation and box clearances at 48 Hz are diagnostics. No intermediate mass trials."))


if __name__ == "__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
