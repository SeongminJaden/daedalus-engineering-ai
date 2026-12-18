"""Diagnostic exact controller/predictor payload after a verified causal estimate on tick 49."""
import json

from .embodiment_fixture_live_mass import INTERVALS, estimate_delayed
from .embodiment_fixture_second_hold import TASK, threshold_history
from .embodiment_fixture_slope_tracking import case
from .embodiment_fixture_wrench import frozen

HOLD_MATRIX_SHA="6ab9c98eccbc88a66f3d013a612f88007bb1ebeac649116249075c63b4a1ee5d"


def override(arm,history,expected,actual_mass):
    measured=estimate_delayed(arm,history)
    if measured!=expected or measured["update_index"]!=49 or measured["last_sample_s"]!=.5:
        raise ValueError("Diagnostic requires identical delayed data, bounded commands, estimate and timing")
    return dict(status="diagnostic_oracle",mass_kg=actual_mass,observed_fit=measured)


def study():
    matrix=frozen("embodiment-fixture-hold-matrix-v1.json",HOLD_MATRIX_SHA)
    control,=(r for r in matrix["second_baseline"] if r["velocity_phase"]==0.)
    if matrix["split"]!="development" or control["criterion"]["ever_qualified"] or control["status"]!="completed":
        raise ValueError("Expected completed nonqualifying baseline control")
    mass=.55
    def callback(arm,history):
        return override(arm,history,control["fit"],mass)
    oracle=case("task_jacobian",role="baseline",task_id=TASK,plant_payload_kg=mass,
                early_fit=(INTERVALS,callback),include_hold=True)
    if any(oracle[k]!=control[k] for k in ("task_sha256","design_sha256","mode")):
        raise ValueError("Transfer task or design mismatch")
    intervention=oracle.pop("fit")
    if intervention["status"]!="diagnostic_oracle":
        raise ValueError("Scheduled diagnostic intervention was not reached")
    return dict(schema="daedalus.fixture_hold_oracle.v1",split="development",task_id=TASK,role="baseline",
                velocity_phase=0.,included_in_policy_scores=False,control_sha256=HOLD_MATRIX_SHA,
                nominal_command_mass_kg=.5,physical_mass_kg=mass,intervention=intervention,
                fitted_control={k:control[k] for k in ("fit","status","criterion","at_2s","at_4s","transfer_position_rms_m",
                                                       "transfer_orientation_rms_rad","clip_counts","peak_requested_nm")},
                oracle=dict(**oracle,**threshold_history(oracle["hold_samples"])),
                scope="Evaluator-only override of controller and predictor mass on tick 49. Same nominal Jacobian "
                      "commands, measured estimator inputs and hidden plant. No second mass update. One targeted "
                      "rigid simulation of a previously identified failure; policy tally remains frozen.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
