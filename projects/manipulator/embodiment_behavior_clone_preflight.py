"""Screen two candidate walls from bounded static readings before spending approach time."""
from itertools import product
import json

import numpy as np
from . import embodiment_behavior_clone_wall_tare as tare

fb = tare.fb
SIGNALS = "embodiment-behavior-clone-wall-tare-v1.json"
SIGNALS_SHA = "59f905ea7ecd8439498b26aa556dc10220d1ea56743f40f6fbb7d839ef78e903"
CYCLE = "embodiment-behavior-clone-recovered-task-v1.json"
CYCLE_SHA = "97e2bac33c1ea41fd25d2528c3253b9ea2c65df8b74c788ea50a879aa31830aa"


def select(readings, tares, sensitivity, error):
    fits = {wall:tare.calibration.identify(sensitivity, readings-background, error)
            for wall,background in tares.items()}
    possible = [w for w,fit in fits.items() if fit["status"] != "inconsistent"]
    unique = len(possible)==1 and fits[possible[0]]["status"]=="identified"
    status = "selected" if unique else ("ambiguous" if possible else "inconsistent")
    return dict(status=status,selected_wall_mm=possible[0] if unique else None,possible_walls_mm=possible)


def timing(matched, reactive, transfer, reading_time):
    if not np.isfinite([matched,reactive,transfer,reading_time]).all() or min(matched,reactive,transfer,reading_time)<0:
        raise ValueError("Expected finite nonnegative times")
    cost = transfer+2*reading_time
    return dict(additional_transfer_s=transfer,assumed_time_per_hold_s=reading_time,
                additional_acquisition_s=cost,preflight_cycle_s=matched+cost,
                reactive_minus_preflight_s=reactive-(matched+cost))


def study():
    signals = fb.dynamics.load(SIGNALS,SIGNALS_SHA)
    cycles = fb.dynamics.load(CYCLE,CYCLE_SHA)
    cal = fb.dynamics.load(tare.access.SOURCE,signals["calibration_sha256"])
    transition = fb.dynamics.load(*tare.calibration.SOURCES["transition"])
    s = np.array([r["sensitivity_nm_per_kg"] for r in cal["holds"]])
    error = signals["per_reading_error_nm"]
    empty,observed = {},{}
    for row in signals["calibration_cases"]:
        wall = row["tare_wall_mm"]
        physical = row["physical_wall_mm"]
        for table,key,value in ((empty,wall,row["tare_nm"]),(observed,physical,row["sensor_nm"])):
            if key in table and not np.array_equal(table[key],value):
                raise ValueError("Conflicting sensor or tare evidence")
            table[key] = np.array(value)
    outcomes = {}
    for wall,readings in observed.items():
        nominal = select(readings,empty,s,error)
        corners = [select(readings+error*np.reshape(signs,(2,2)),empty,s,error)
                   for signs in product((-1,1),repeat=4)]
        outcomes[str(wall)] = dict(nominal=nominal,correct_corners=sum(r["selected_wall_mm"]==wall for r in corners),
                                   abstaining_corners=sum(r["selected_wall_mm"] is None for r in corners),corners=len(corners))
    # Counterfactual resolution test on the same four readings, without changing physical labels.
    ambiguous = select(observed[2],empty,s,.1)
    inconsistent = select((observed[2]+observed[3])/2,empty,s,error)
    matched = cycles["matched_cycle"]["completed_cycle_s"]
    reactive = cycles["corrected_cycle"]["completed_cycle_s"]
    travel = transition["duration_s"]
    difference = (cycles["corrected_cycle"]["observed_ticks"]-cycles["matched_cycle"]["observed_ticks"])/cycles["controller_hz"]
    return fb.bc.seal(dict(schema="daedalus.bc_preflight.v1",signal_sha256=SIGNALS_SHA,cycle_sha256=CYCLE_SHA,
        calibration_sha256=signals["calibration_sha256"],transition_sha256=tare.calibration.SOURCES["transition"][1],
        nominal_error_nm=error,static_selection=outcomes,abstention_controls=dict(
            relaxed_0p1_nm=ambiguous,midpoint_observations=inconsistent),matched_cycle_s=matched,reactive_cycle_s=reactive,
        maximum_extra_acquisition_for_tie_s=difference,full_transfer_break_even_per_hold_s=(difference-travel)/2,
        timing_cases={k:timing(matched,reactive,t,.05) for k,t in (("holds_already_visited",0.),("dedicated_transfer",travel))},
        scope="Selector receives four torque readings, candidate empty-arm torques, common sensitivities and error "
              "bound. Physical labels are used only for scoring. Abstention blocks approach. Timing applies only "
              "to the archived 2 mm plant and assumes correct identification reproduces the matched run. The "
              "two 50 ms acquisitions are illustrative and include both channels simultaneously. The 2 s move "
              "is a nominal commanded duration. Loaded stabilization, access to the first hold, sensor latency, "
              "switching costs and hardware qualification are unmeasured."))


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
