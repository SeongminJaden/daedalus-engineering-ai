"""Exploratory one-shot payload update on the nominal compensated Jacobian command."""
import json
from .embodiment_fixture_early import fit_first
from .embodiment_fixture_matched import MISMATCH_SHA, compare
from .embodiment_fixture_slope_tracking import ROLE, TASK, case
from .embodiment_fixture_wrench import frozen

INTERVALS=48


def estimate_delayed(arm,history):
    return fit_first(arm,history,intervals=INTERVALS,velocity_phase=0.)


def study():
    old=frozen("embodiment-fixture-slope-tracking-v1.json",MISMATCH_SHA)
    control=next(row for row in old["cases"] if row["mode"]=="task_jacobian")
    updated=case("task_jacobian",early_fit=(INTERVALS,estimate_delayed))
    comparison=compare(control,updated)
    return dict(schema="daedalus.fixture_live_mass.v1",task_id=TASK,role=ROLE,split="development",
                no_update_sha256=MISMATCH_SHA,no_update=control,with_update=updated,
                updated_minus_no_update=comparison["matched_minus_mismatch"],
                frozen_commands_kg=.5,initial_controller_predictor_kg=.5,physical_plant_kg=.55,
                estimator_intervals=INTERVALS,scheduled_update_tick=INTERVALS+1,latest_observation_s=INTERVALS/96,
                position_phase=0.,velocity_phase=0.,control_hz=96,plant_hz=192,predictor_hz=96,score_hz=48,
                scope="One transfer-only update at tick 49 from 48 completed delayed encoder and applied-torque "
                      "intervals. The estimator quantizes its inputs. The controller and predictor adopt a valid fit "
                      "without changing the position commands. Missing fit keeps the prior mass. No hold or reserved evaluation.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
