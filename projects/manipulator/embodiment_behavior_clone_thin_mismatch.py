"""Retain the 3 mm controller model on the loaded 2 mm development plant."""
import json
import numpy as np
from . import embodiment_behavior_clone_thin_task as previous

access, fb = previous.access, previous.fb


def study():
    src = fb.dynamics.load(previous.SOURCE,previous.SOURCE_SHA)
    _,_,pair,_,_,controller,key = access.loaded.model.source.matched.inputs()
    plant = access.geometry(controller,src["sections"])
    if key != src["sections"]["3"]["arm_sha256"] or src["plant_payload_kg"] != src["controller_payload_kg"] or src["plant_payload_kg"] != .25:
        raise ValueError("Incompatible control or point payload")
    start,end = (np.asarray(src[k]) for k in ("start_q_rad","goal_q_rad"))
    stand = np.asarray(pair["policies"]["learned"]["knots"][0]["q_rad"])
    state,case = access.loaded.run_loaded_state(plant,start,end,stand,.25,steps=4,
                                                controller_payload_kg=.25,controller_arm=controller)
    row = dict(last_state=access.bracket.snapshot(state),loaded=case,summary=access.bracket.previous.summarize(case,4))
    row["verification"] = access.tare.access.check_hold(plant,end,row)
    return fb.bc.seal(dict(schema="daedalus.bc_thin_mismatch.v1",source_sha256=previous.SOURCE_SHA,
        plant_sha256=src["sections"]["2"]["arm_sha256"],controller_sha256=key,plant_hz=192,controller_hz=48,
        plant_payload_kg=.25,controller_payload_kg=.25,stale=row,matched_summary=src["thin"]["summary"],
        matched_verification=src["thin"]["verification"], scope="One synthetic development trajectory. "
        "Only the controller forearm wall changes from 2 to 3 mm. Physical plant, load, route, estimator-free "
        "state feedback, actuator limits and dwell rule are fixed. No downstream task or physical contact model."))


if __name__ == "__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
