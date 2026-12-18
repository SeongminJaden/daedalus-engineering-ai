"""Compare unchanged and refitted holds with both estimator velocity grids shifted half a step."""
from concurrent.futures import ProcessPoolExecutor
import hashlib
import json

from .embodiment_fixture_quarter_hold import delayed_hold_evidence
from .embodiment_fixture_refit import (HOLD_TICK, ROOT, TASK, WINDOW, fit_first, history_digest, inputs,
                                       predict, refit, replay, score)

ZERO_SHA256 = "6fc6ae8d5560b1c6e747202e3e4a9c858e64cfef435c4aacfa68b2055e616c7e"
PHASE = .5


def source():
    raw = (ROOT/"embodiment-fixture-refit-v1.json").read_bytes()
    if hashlib.sha256(raw).hexdigest() != ZERO_SHA256:
        raise ValueError("Frozen zero-phase comparison digest mismatch")
    return json.loads(raw)


def run(key, *, early_phase=PHASE, hold_phase=PHASE, expected_prehold_sha256=None, task_id=TASK, sum_over_time=False):
    role, repeat = key
    arm,task,design = inputs(role,task_id)
    return run_loaded(role,repeat,arm,task,design,early_phase,hold_phase,expected_prehold_sha256,sum_over_time)


def run_loaded(role,repeat,arm,task,design,early_phase,hold_phase,expected_prehold_sha256,sum_over_time):
    first = dict(status="update_not_reached",mass_kg=None)
    second = dict(status="hold_not_reached" if repeat else "not_requested",mass_kg=None)
    def early(history):
        first.update(fit_first(arm,history,intervals=WINDOW,velocity_phase=early_phase))
        return .5 if first["mass_kg"] is None else first["mass_kg"]
    def hold(history):
        digest = expected_prehold_sha256 or history_digest(history[-49:])
        second.update(refit(arm,history,dict(raw_history_sha256=digest),velocity_phase=hold_phase,sum_over_time=sum_over_time))
        if second["mass_kg"] is not None:
            return second["mass_kg"]
        return .5 if first["mass_kg"] is None else first["mass_kg"]
    run_result = replay(arm,design,16,10.,plant_substeps=2,integrator="rk4",observation_delay_updates=1,
                        predictor=predict,actual_payload_kg=.55,early_payload_update=(WINDOW,early),
                        terminal_hold_updates=HOLD_TICK,hold_mass_estimator=hold if repeat else None)
    outcome = score(arm,task,design,run_result)
    passed = (first["mass_kg"] is not None and (not repeat or second["mass_kg"] is not None)
              and run_result["status"]=="completed" and not any(run_result["clip_steps"])
              and outcome["at_4s"] is not None and outcome["criterion"]["ever_qualified"])
    return dict(role=role,mode="refit" if repeat else "single",task_sha256=task["task_sha256"],
                design_sha256=design["design_sha256"],first_fit=first,hold_fit=second,
                prehold_evidence=delayed_hold_evidence(run_result["control_trace"]),passed_sampled_task=passed,
                status=run_result["status"],elapsed_s=run_result["elapsed_s"],stop_joints=run_result["stop_joints"],
                clip_counts=run_result["clip_steps"],peak_requested_nm=run_result["peak_requested_nm"],**outcome)


def pair(zero,single,repeat):
    for k in ("role","design_sha256","task_sha256"):
        if not zero[k] == single[k] == repeat[k]:
            raise ValueError("Expected same arm and station")
    fields = ("first_fit","prehold_evidence","transfer_samples","transfer_position_rms_m","transfer_orientation_rms_rad","at_2s")
    if any(single[k] != repeat[k] for k in fields):
        raise ValueError("Shifted trials differ before hold onset")
    evidence = single["prehold_evidence"]
    if (not evidence or repeat["hold_fit"].get("raw_history_sha256") != evidence["raw_history_sha256"]
            or single["first_fit"].get("raw_history_sha256") != zero["first_fit"]["raw_history_sha256"]):
        raise ValueError("Expected identical evidence before each intervention")
    return dict(role=single["role"],matched_shifted_prehold_sha256=evidence["raw_history_sha256"],
                matched_first_window_sha256=single["first_fit"]["raw_history_sha256"],
                zero_phase_refit=dict(hold_fit=zero["hold_fit"],criterion=zero["criterion"],at_4s=zero["at_4s"]),
                single=single,refit=repeat)


def study():
    prior = source()
    keys = [(role,repeat) for role in ("candidate","baseline") for repeat in (False,True)]
    with ProcessPoolExecutor(max_workers=4) as pool:
        rows = dict(zip(keys,pool.map(run,keys),strict=True))
    cases = [pair(row,rows[row["role"],False],rows[row["role"],True]) for row in prior["cases"]]
    return dict(schema="daedalus.fixture_refit_phase.v1",split="development",task_id=TASK,zero_phase_sha256=ZERO_SHA256,
                early_intervals=12,hold_intervals=48,position_phase=0.,early_velocity_phase=PHASE,hold_velocity_phase=PHASE,
                controller_hz=96,plant_hz=192,score_hz=48,observation_delay_updates=1,initial_model_kg=.5,
                evaluator_physical_payload_kg=.55,cases=cases)


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
