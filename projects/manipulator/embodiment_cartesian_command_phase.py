"""Sample command-clock phase on the frozen hold-end position controller."""
import json
from concurrent.futures import ProcessPoolExecutor

from . import embodiment_cartesian_position_feedforward as position

base = position.base
SOURCE = ("embodiment-cartesian-position-feedforward-v1.json",
          "e673dd904e725cd63043ce00d849a29e4320e77043816fa2d32e153efa6a36ef")
PHASES = (0.0, 0.4, 0.8)


def evaluate(case, route):
    bc = base.retime.policy.learned.bc
    arm = bc._changed_forearm_length(bc.build_arm(), case["forearm_delta_m"])
    trial = route["policies"][case["policy"]]
    if bc._digest(arm.model_dump(mode="json")) != case["design_sha256"] or bc._digest(trial) != case["reference_sha256"]:
        raise ValueError("Design or reference mismatch")
    rows = []
    for pair in case["pairs"]:
        control = pair["position_run"]
        for phase in PHASES:
            run = control if phase == 0 else base.replay(
                arm, trial, case["segment_s"], control["plant_hz"],
                hold_acceleration=position.position_acceleration, command_phase=phase)
            if run["sites"][0] != control["sites"][0]:
                raise ValueError("Changed initial conditions")
            rows.append(dict(phase=phase, control_sha256=bc._digest(control), **run))
    return {**{k:v for k,v in case.items() if k != "pairs"}, "runs":rows}


def study():
    load = base.retime.policy.segments.load
    parent = load(*SOURCE)
    if (parent["route_sha256"] != base.retime.SOURCE[1] or
        (parent["control_hz"], parent["kp"], parent["kd"]) != (base.CONTROL_HZ, base.fb.KP, base.fb.KD)):
        raise ValueError("Source protocol mismatch")
    routes = {r["record_id"]:r for r in load(*base.retime.SOURCE)["records"]}
    with ProcessPoolExecutor(max_workers=2) as pool:
        cases = list(pool.map(evaluate, parent["cases"], [routes[c["record_id"]] for c in parent["cases"]]))
    return dict(schema="daedalus.cartesian_command_phase.v1", source_sha256=SOURCE[1],
                route_sha256=parent["route_sha256"], split=parent["split"], phases=PHASES,
                control_hz=parent["control_hz"], kp=parent["kp"], kd=parent["kd"], cases=cases,
                scope="Initial command at zero; first hold ends on shifted clock, final hold at fixed deadline. "
                      "Zero phase reuses pinned control. Three sampled phases on one unloaded development route.")


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, sort_keys=True, allow_nan=False))
