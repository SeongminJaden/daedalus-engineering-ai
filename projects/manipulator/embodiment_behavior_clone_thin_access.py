"""Matched point-load approach and hold after thinning only the forearm wall."""
import json
import numpy as np
from . import embodiment_behavior_clone_wall_tare as tare

fb, bracket = tare.fb, tare.access.bracket
loaded = bracket.loaded
GEOMETRY = "embodiment-behavior-clone-entry-load-v1.json"
GEOMETRY_SHA = "82f40825789cd85264591a5e69465040fc302bff6f58f86818342e709137ac74"


def geometry(original, catalog):
    arms = {w:tare.beam.section_arm(original,(50,70,w)) for w in (2,3)}
    for w,arm in arms.items():
        if fb.bc._digest(arm.model_dump(mode="json")) != catalog[str(w)]["arm_sha256"]:
            raise ValueError("Changed section design")
    restored = arms[2].model_copy(deep=True)
    restored.link("forearm").genome.section.wall_thickness_m = .003
    if restored.model_dump() != original.model_dump():
        raise ValueError("Unexpected change outside wall thickness")
    return arms[2]


def study():
    catalog = fb.dynamics.load(GEOMETRY,GEOMETRY_SHA)["sections"]
    previous = fb.dynamics.load(bracket.continuation.SOURCE,bracket.continuation.SOURCE_SHA)
    route = fb.dynamics.load(loaded.settle.replay.SOURCE,loaded.settle.replay.SOURCE_SHA)
    _,_,pair,_,_,original,key = loaded.model.source.matched.inputs()
    if key != previous["plant_sha256"] or key != route["plant_sha256"] or previous["plant_payload_kg"] != .25:
        raise ValueError("Incompatible control or route")
    arm = geometry(original,catalog)
    start,end = np.asarray(route["routes"]["direct"]["knots_rad"])
    stand = np.array(pair["policies"]["learned"]["knots"][0]["q_rad"])
    state,case = loaded.run_loaded_state(arm,start,end,stand,.25,steps=4,controller_payload_kg=.25)
    row = dict(last_state=bracket.snapshot(state),loaded=case,summary=bracket.previous.summarize(case,4))
    row["verification"] = tare.access.check_hold(arm,end,row)
    control = previous["rows"]["matched_192"]
    return fb.bc.seal(dict(schema="daedalus.bc_thin_access.v1", geometry_sha256=GEOMETRY_SHA,
        exact_control_sha256=bracket.continuation.SOURCE_SHA,route_sha256=loaded.settle.replay.SOURCE_SHA,
        plant_hz=192,controller_hz=48,plant_payload_kg=.25,controller_payload_kg=.25,
        sections={k:catalog[k] for k in ("2","3")},start_q_rad=start.tolist(),goal_q_rad=end.tolist(),
        thin=row,control_summary=control["summary"],control_hold_terminal_sample=control["loaded"]["hold"]["trace"][-1],
        scope="Synthetic 2 mm rigid plant and matching controller on identical fixed references, 96 motion ticks "
              "and at most 72 hold ticks. Positive sampled box clearance and static wall mass do not model "
              "compliance or contacts. Downstream 2 mm task remains untested."))


if __name__ == "__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
