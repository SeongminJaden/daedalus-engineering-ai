"""Change only the in-motion estimator velocity grid origin on a fixed development transfer."""
import json
from .embodiment_fixture_early import fit_first
from .embodiment_fixture_live_mass import INTERVALS
from .embodiment_fixture_matched import compare
from .embodiment_fixture_slope_tracking import ROLE, TASK, case
from .embodiment_fixture_wrench import frozen

ZERO_SHA = "db2c407c230cb3078a7daa681d9aa4248738d0f7837b156c523f6605328e0263"


def fit_shifted(arm, history):
    return fit_first(arm,history,intervals=INTERVALS,velocity_phase=.5)


def assess(zero,shifted):
    comparison=compare(zero,shifted)
    controls=("raw_history_sha256","first_sample_s","last_sample_s","intervals","update_index","update_s")
    for key in controls:
        if key not in zero["fit"] or zero["fit"][key]!=shifted["fit"].get(key):
            raise ValueError("Pre-update evidence or update timing differs")
    deltas=comparison["matched_minus_mismatch"]
    if deltas is not None:
        for key in ("position_norm_m","angle_rad"):
            deltas["terminal_"+key]=shifted["at_2s"][key]-zero["at_2s"][key]
    before,after=(row["fit"]["mass_kg"] for row in (zero,shifted))
    return dict(phase_minus_zero=deltas,estimate_change_kg=None if before is None or after is None else after-before,
                matched_raw_history_sha256=zero["fit"]["raw_history_sha256"])


def study():
    archive=frozen("embodiment-fixture-live-mass-v1.json",ZERO_SHA)
    if (archive["split"],archive["task_id"],archive["role"],archive["velocity_phase"],archive["position_phase"],
        archive["scheduled_update_tick"])!=("development",TASK,ROLE,0.,0.,INTERVALS+1):
        raise ValueError("Unexpected zero-phase control")
    zero=archive["with_update"]
    half=case("task_jacobian",early_fit=(INTERVALS,fit_shifted))
    return dict(schema="daedalus.fixture_live_phase.v1",split="development",task_id=TASK,role=ROLE,
                zero_sha256=ZERO_SHA,position_phase=0.,velocity_step_rad_s=.01,velocity_phases=[0.,.5],
                physical_plant_kg=.55,frozen_command_kg=.50,zero=zero,half=half,**assess(zero,half),
                scope="Only the estimator velocity grid origin shifts by 0.005 rad/s. Same raw encoder and "
                      "clipped torque history through 0.5 s, one update at tick 49, same predictor and controller. "
                      "One synthetic rigid transfer. No hold, reserved scoring or physical encoder validation.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
