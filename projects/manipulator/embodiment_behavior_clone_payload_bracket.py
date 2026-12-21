"""Screen two controller payload estimates against the matched 250 g access control."""
from concurrent.futures import ProcessPoolExecutor
import json
import numpy as np
from . import embodiment_behavior_clone_loaded_task as continuation

fb, model, loaded = continuation.fb, continuation.model, continuation.loaded
previous = continuation.previous


def snapshot(state):
    return dict(q_rad=state[0].tolist(), v_rad_s=state[1].tolist())


def run(mass):
    linked = fb.dynamics.load(previous.SOURCE, previous.SOURCE_SHA)
    access = fb.dynamics.load(loaded.settle.replay.SOURCE, linked["access_sha256"])
    _, _, pair, _, _, arm, key = model.source.matched.inputs()
    if key != linked["plant_sha256"] or linked["plant_payload_kg"] != .25 or access["duration_s"] != 2.:
        raise ValueError("Incompatible plant or approach")
    start, end = np.asarray(access["routes"]["direct"]["knots_rad"])
    stand = np.array(pair["policies"]["learned"]["knots"][0]["q_rad"])
    state, row = loaded.run_loaded_state(arm, start, end, stand, .25, steps=4, controller_payload_kg=mass)
    return dict(plant_hz=192, controller_payload_kg=mass, loaded=row, last_state=snapshot(state),
                summary=previous.summarize(row, 4))


def study():
    src = fb.dynamics.load(continuation.SOURCE, continuation.SOURCE_SHA)
    if src["source_sha256"] != previous.SOURCE_SHA or src["plant_payload_kg"] != .25:
        raise ValueError("Changed matched control")
    with ProcessPoolExecutor(max_workers=2) as pool:
        low, high = pool.map(run, (.225, .275))
    control = src["rows"]["matched_192"]
    cases = {"225g": low, "250g": control, "275g": high}
    comparison = {}
    for label, row in cases.items():
        data = row["loaded"]
        hold = data["hold"]
        comparison[label] = dict(approach_endpoint_change_m=row["summary"]["final_observed_approach_error_m"]
                                 -control["summary"]["final_observed_approach_error_m"],
            hold_final_error_m=None if hold is None else hold["trace"][-1]["position_norm_m"],
            hold_final_speed_m_s=None if hold is None else hold["trace"][-1]["speed_m_s"],
            task_status="eligible" if "release_state" in data else "unreached")
    return fb.bc.seal(dict(schema="daedalus.bc_payload_bracket.v1", source_sha256=continuation.SOURCE_SHA,
        plant_sha256=src["plant_sha256"], plant_payload_kg=.25, plant_hz=192, controller_hz=48,
        hold_budget_ticks=loaded.settle.MAX_HOLD_TICKS, approach_ticks=96, cases=cases, comparison=comparison,
        scope="Two synthetic payload estimates and one archived matched control share a 250 g TCP point load. "
              "Each hold begins with its own approach state. Task eligibility uses the archived sampled dwell rule. "
              "No task continuation in this comparison. Clearance uses outer boxes at controller ticks."))


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, sort_keys=True, allow_nan=False))
