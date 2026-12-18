"""Compare stale and predicted feedback with an actual payload ten percent above the model."""
import hashlib
import json

from .embodiment_control_rate import matched_metrics
from .embodiment_path_replay import COM, PATH_SHA256, ROOT, qualified_designs, replay
from .embodiment_predictor import DELAY_SHA256, predict

PREDICTOR_SHA256 = "a925b0b088fc3e794a9c53cf285d80a98b111bd572c665eac2e6d97b097a2472"


def control_cases(name, digest):
    raw = (ROOT/name).read_bytes()
    if hashlib.sha256(raw).hexdigest() != digest:
        raise ValueError("Nominal control archive digest mismatch")
    return {c["design_sha256"]:c for c in json.loads(raw)["cases"]}


def study():
    nominal_stale = control_cases("embodiment-delay-v1.json",DELAY_SHA256)
    nominal_predicted = control_cases("embodiment-predictor-v1.json",PREDICTOR_SHA256)
    designs = []
    for role,choice,arm,design in qualified_designs():
        runs = [replay(arm,design,16,10.,plant_substeps=2,integrator="rk4",observation_delay_updates=1,
                       predictor=callback,actual_payload_kg=.55) for callback in (None,predict)]
        ticks, metrics = matched_metrics(arm,design,runs)
        digest = choice["design_sha256"]
        cases = []
        for mode,run,metric,nominal,key in zip(("stale","predicted"),runs,metrics,
                (nominal_stale[digest],nominal_predicted[digest]),("one_update_matched_errors","errors")):
            comparable = ticks == nominal["matched_ticks"]
            nominal_rms = nominal[key]["tracking"]["rms_position_m"] if comparable else None
            cases.append(dict(mode=mode,status=run["status"],stop_joints=run["stop_joints"],elapsed_s=run["elapsed_s"],
                              updates=run["evaluated_steps"],plant_steps=run["evaluated_plant_steps"],
                              clip_counts=run["clip_steps"],first_clip_s=run["first_clip_s"],
                              peak_requested_nm=run["peak_requested_nm"],errors=metric,
                              nominal_payload_tracking_rms_on_same_ticks_m=nominal_rms))
        designs.append(dict(role=role,design_sha256=digest,matched_ticks=ticks,runs=cases,
                            predicted_minus_stale_rms_m=metrics[1]["tracking"]["rms_position_m"]-
                                                        metrics[0]["tracking"]["rms_position_m"]))
    return dict(schema="daedalus.payload_mismatch.v1",path_sha256=PATH_SHA256,nominal_stale_sha256=DELAY_SHA256,
                nominal_predictor_sha256=PREDICTOR_SHA256,physical_payload_kg=.55,controller_payload_kg=.5,
                predictor_payload_kg=.5,payload_center_tool_m=COM,controller_hz=96,plant_hz=192,score_hz=48,
                observation_delay_updates=1,predictor_rk4_steps_per_hold=1,duration_s=2.,limits_nm=[10.]*6,
                model="Only the plant point mass changes, including gravity, acceleration and velocity-dependent load. "
                      "Rigid links and tool-frame payload center are shared. Scores use common ticks, including rest.",
                cases=designs)


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
