"""Replicate the candidate's in-transfer estimator phase comparison at development station two."""
from concurrent.futures import ProcessPoolExecutor
import json

from .embodiment_fixture_live_mass import INTERVALS, estimate_delayed
from .embodiment_fixture_live_phase import assess, fit_shifted
from .embodiment_fixture_slope_tracking import ROLE, case
from .embodiment_fixture_wrench import frozen

FIRST_SHA = "071cdc2e88335ab418e9f343cc9e1a320ef75b9b2b35720e298034f48e7167df"
TASK = "panel_rows-02"


def trial(phase):
    if phase not in (0.,.5):
        raise ValueError("Expected zero or half-step velocity origin")
    estimator=estimate_delayed if phase==0. else fit_shifted
    return case("task_jacobian",task_id=TASK,role=ROLE,early_fit=(INTERVALS,estimator))


def study():
    first=frozen("embodiment-fixture-paired-phase-v1.json",FIRST_SHA)
    if (first["split"],first["task_id"])!=("development","panel_rows-01"):
        raise ValueError("Unexpected first-station control")
    reference=first["arms"][ROLE]
    with ProcessPoolExecutor(max_workers=2) as pool:
        zero,half=pool.map(trial,(0.,.5))
    if (zero["design_sha256"]!=reference["zero"]["design_sha256"] or
            zero["task_sha256"]==reference["zero"]["task_sha256"]):
        raise ValueError("Expected same arm and distinct station")
    paired=assess(zero,half)
    if zero["fit"]["update_index"]!=49 or zero["fit"]["last_sample_s"]!=.5:
        raise ValueError("Unexpected estimator timing")
    return dict(schema="daedalus.fixture_second_phase.v1",task_id=TASK,split="development",role=ROLE,
                first_station_sha256=FIRST_SHA,first_station_phase_minus_zero=reference["phase_minus_zero"],
                zero=zero,half=half,**paired,command_payload_kg=.50,plant_payload_kg=.55,
                scheduled_update_tick=49,control_hz=96,plant_hz=192,predictor_hz=96,score_hz=48,
                scope="Candidate only on the second development transfer. Row-specific frozen compensated "
                      "commands; only estimator velocity grid origin varies. No hold, elastic dynamics, or reserved scoring.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
