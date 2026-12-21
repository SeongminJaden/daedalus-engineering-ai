"""Continue the verified thin-wall release using the original 72-update command."""
import json
import numpy as np
from . import embodiment_behavior_clone_calibrated_task as matched
from . import embodiment_behavior_clone_thin_access as access

fb = matched.fb
SOURCE = "embodiment-behavior-clone-thin-access-v1.json"
SOURCE_SHA = "910b4a0252bff63a067f371e3d2cb48aac8ab0f262c6003b67dc10af95958ddd"


def study():
    source = fb.dynamics.load(SOURCE,SOURCE_SHA)
    exact = fb.dynamics.load(matched.CONTROL,matched.CONTROL_SHA)
    original = access.loaded.model.source.matched.inputs()[-2]
    arm = access.geometry(original,source["sections"])
    key = source["sections"]["2"]["arm_sha256"]
    row = source["thin"]
    if (source["sections"]["3"]["arm_sha256"] != exact["plant_sha256"] or
            source["plant_payload_kg"] != source["controller_payload_kg"] or source["plant_payload_kg"] != .25 or
            not access.tare.access.check_hold(arm,source["goal_q_rad"],row)["eligible"]):
        raise ValueError("Unmatched calibration or unqualified release")
    initial = row["loaded"]["release_state"]
    state = tuple(np.array(initial[k]) for k in ("q_rad","v_rad_s"))
    last, task = matched.control.run_task(state,.25,key,installed_arm=arm)
    return fb.bc.seal(dict(schema="daedalus.bc_thin_task.v1",source_sha256=SOURCE_SHA,
        control_sha256=matched.CONTROL_SHA,pose_sha256=exact["pose_sha256"],plant_sha256=key,controller_sha256=key,
        control_plant_sha256=exact["plant_sha256"],plant_payload_kg=.25,controller_payload_kg=.25,
        controller_hz=48,plant_hz=192,initial_state=initial,last_state=last,task=task,
        thin_minus_control=matched.control.prior.difference(task,exact["task"]),
        scope="Matched rigid 2 mm dynamics at the frozen 3 mm kinematic reference. Each design starts at its "
              "own confirmed release. Sampled outer-box clearance, ideal torque authority and known mass. "
              "Flexible deformation, physical contact and hardware response unassessed."))


if __name__ == "__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
