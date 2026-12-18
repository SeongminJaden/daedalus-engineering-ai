"""Exploratory two-second stationary hold after the candidate's first compensated transfer."""
from concurrent.futures import ProcessPoolExecutor
import json

from .embodiment_fixture_live_mass import INTERVALS, estimate_delayed
from .embodiment_fixture_live_phase import fit_shifted
from .embodiment_fixture_paired_phase import CANDIDATE_SHA
from .embodiment_fixture_slope_tracking import ROLE, TASK, case
from .embodiment_fixture_wrench import frozen


def verify_transfer(previous,current):
    keys=("design_sha256","task_sha256","mode","fit","transfer_samples","at_2s",
          "transfer_position_rms_m","transfer_orientation_rms_rad","rigid_command_tracking_rms_m")
    if any(previous[k]!=current[k] for k in keys):
        raise ValueError("Transfer history, fit or scores differ from frozen control")


def trial(phase):
    if phase not in (0.,.5):
        raise ValueError("Expected zero or half-step origin")
    estimator=estimate_delayed if phase==0. else fit_shifted
    return case("task_jacobian",early_fit=(INTERVALS,estimator),include_hold=True)


def study():
    old=frozen("embodiment-fixture-live-phase-v1.json",CANDIDATE_SHA)
    if (old["task_id"],old["role"],old["split"])!=(TASK,ROLE,"development"):
        raise ValueError("Unexpected transfer control")
    cases=[]
    with ProcessPoolExecutor(max_workers=2) as pool:
        for phase,key,current in zip((0.,.5),("zero","half"),pool.map(trial,(0.,.5)),strict=True):
            verify_transfer(old[key],current)
            cases.append(dict(velocity_phase=phase,**current))
    return dict(schema="daedalus.fixture_phase_hold.v1",split="development",task_id=TASK,role=ROLE,
                archived_transfer_sha256=CANDIDATE_SHA,transfer_s=2.,hold_s=2.,position_limit_m=.0005,
                speed_limit_m_s=.001,dwell_s=.25,score_hz=48,scheduled_mass_update_tick=49,cases=cases,
                scope="Exploratory continuation from the matched transfer endpoint, retaining state, predictor "
                      "history and the single mass fit. Hold the final compensated joint command fixed, score "
                      "the original Cartesian endpoint on the rigid plant. No hold-onset fit or reserved trials.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
