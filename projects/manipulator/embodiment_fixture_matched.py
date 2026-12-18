"""Plant-mass control on two frozen compensated references for the development candidate."""
from concurrent.futures import ProcessPoolExecutor
import json

from .embodiment_fixture_slope_tracking import FEEDFORWARD_SHA, ROLE, TASK, TORQUE_SHA, case
from .embodiment_fixture_wrench import frozen

MISMATCH_SHA = "cf6bfd38ff565380e350f94e86f1268c5c1e3fb898913e9be1ae74926405e5ab"


def compare(control, matched):
    for key in ("mode","task_sha256","design_sha256"):
        if matched[key]!=control[key]:
            raise ValueError("Mismatched paired transfer identity")
    complete=all(r["status"]=="completed" and r["updates"]==192 and r["transfer_samples"]==97
                 for r in (control,matched))
    keys=("transfer_position_rms_m","transfer_orientation_rms_rad","rigid_command_tracking_rms_m")
    differences={k:matched[k]-control[k] for k in keys} if complete else None
    return dict(mode=matched["mode"],matched=matched,mismatch=control,matched_minus_mismatch=differences)


def matched_case(mode):
    return case(mode,plant_payload_kg=.50)


def study():
    old=frozen("embodiment-fixture-slope-tracking-v1.json",MISMATCH_SHA)
    if (old["split"],old["task_id"],old["role"],old["feedforward_sha256"],old["torque_sha256"],
        old["command_model_payload_kg"],old["controller_predictor_payload_kg"],old["physical_plant_payload_kg"])!=(
            "development",TASK,ROLE,FEEDFORWARD_SHA,TORQUE_SHA,.50,.50,.55):
        raise ValueError("Invalid frozen mismatch control")
    modes=("finite_difference","task_jacobian")
    with ProcessPoolExecutor(max_workers=2) as pool:
        cases=[compare(next(c for c in old["cases"] if c["mode"]==r["mode"]),r) for r in pool.map(matched_case,modes)]
    return dict(schema="daedalus.fixture_matched.v1",task_id=TASK,role=ROLE,split="development",
                mismatch_sha256=MISMATCH_SHA,feedforward_sha256=FEEDFORWARD_SHA,torque_sha256=TORQUE_SHA,
                command_controller_predictor_kg=.50,matched_plant_kg=.50,mismatch_plant_kg=.55,
                control_hz=96,plant_rk4_hz=192,predictor_rk4_hz=96,delay_updates=1,score_hz=48,cases=cases,
                scope="Plant mass is the sole changed simulation input. Known mass diagnostic on rigid row 01 "
                      "transfer, six ideal joint outputs, position scored against original task. No hold or "
                      "adaptation, flexible plant, or additional fixture replication.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
