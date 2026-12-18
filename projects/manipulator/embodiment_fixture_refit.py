"""Matched causal mass refit at hold onset following the 12-interval panel transfer."""
from concurrent.futures import ProcessPoolExecutor
import hashlib
import json

from .embodiment_fixture_early import estimate, quantized_history
from .embodiment_fixture_quarter_hold import (HZ, HOLD_TICK, ROOT, TASK, WINDOW, fit_first,
                                              history_digest, inputs, predict, replay, score)

HOLD_SHA256 = "77aca811dfe31b58f7a26537c3310989c38f8907866adebc1dafed397ade160a"


def control(role):
    raw = (ROOT/"embodiment-fixture-quarter-hold-v1.json").read_bytes()
    if hashlib.sha256(raw).hexdigest() != HOLD_SHA256:
        raise ValueError("Frozen single-fit hold digest mismatch")
    return next(c for c in json.loads(raw)["cases"] if c["role"]==role)


def refit(arm,history,expected, *, velocity_phase=0., sum_over_time=False):
    # At tick 192 the newest observed state ends at tick 191. Exclude all newer commands.
    if len(history)!=HOLD_TICK-1:
        raise ValueError("Expected the delayed hold-onset history at tick 192")
    fields = ("start_s","end_s","q_rad","qd_rad_s","applied_nm")
    rows = [{k:r[k] for k in fields} for r in history[-49:]]
    digest = history_digest(rows)
    if (rows[0]["end_s"]!=143/HZ or rows[-1]["end_s"]!=191/HZ or digest!=expected["raw_history_sha256"]):
        raise ValueError("Pre-hold state and torque window differs from the frozen trial")
    samples = quantized_history(rows,0.,velocity_phase)
    fit = (estimate(arm,samples,intervals=48,sum_over_time=True) if sum_over_time
           else estimate(arm,samples,intervals=48))
    return dict(**fit,raw_history_sha256=digest,update_index=HOLD_TICK,update_s=HOLD_TICK/HZ)


def case(role):
    prior = control(role)
    arm,task,design = inputs(role,TASK)
    if (prior["design_sha256"],prior["task_sha256"]) != (design["design_sha256"],task["task_sha256"]):
        raise ValueError("Matched arm and panel station required")
    first = dict(status="update_not_reached",mass_kg=None)
    second = dict(status="hold_not_reached",mass_kg=None)
    def early(history):
        first.update(fit_first(arm,history,intervals=WINDOW))
        if first != prior["fit"]:
            raise ValueError("First fit differs from the frozen 12-interval trial")
        return .5 if first["mass_kg"] is None else first["mass_kg"]
    def hold(history):
        second.update(refit(arm,history,prior["prehold_evidence"]))
        if second["mass_kg"] is not None:
            return second["mass_kg"]
        return .5 if first["mass_kg"] is None else first["mass_kg"]
    run = replay(arm,design,16,10.,plant_substeps=2,integrator="rk4",observation_delay_updates=1,
                 predictor=predict,actual_payload_kg=.55,early_payload_update=(WINDOW,early),
                 terminal_hold_updates=192,hold_mass_estimator=hold)
    outcome = score(arm,task,design,run)
    transfer_keys = ("at_2s","transfer_samples","transfer_position_rms_m","transfer_orientation_rms_rad")
    if any(prior[k]!=outcome[k] for k in transfer_keys):
        raise ValueError("Transfer differs before the hold refit")
    passed = (first["mass_kg"] is not None and second["mass_kg"] is not None and run["status"]=="completed"
              and not any(run["clip_steps"]) and outcome["at_4s"] is not None and outcome["criterion"]["ever_qualified"])
    return dict(role=role,design_sha256=design["design_sha256"],task_sha256=task["task_sha256"],first_fit=first,
                hold_fit=second,transfer_verified=True,single_fit_criterion=prior["criterion"],single_fit_at_4s=prior["at_4s"],
                status=run["status"],elapsed_s=run["elapsed_s"],clip_counts=run["clip_steps"],stop_joints=run["stop_joints"],
                peak_requested_nm=run["peak_requested_nm"],passed_sampled_task=passed,**outcome)


def study():
    with ProcessPoolExecutor(max_workers=2) as pool:
        cases = list(pool.map(case,("candidate","baseline")))
    return dict(schema="daedalus.fixture_refit.v1",task_id=TASK,split="development",single_fit_hold_sha256=HOLD_SHA256,
                controller_hz=HZ,plant_hz=192,score_hz=48,velocity_phase=0.,position_phase=0.,
                observation_delay_updates=1,early_intervals=12,hold_intervals=48,initial_model_kg=.5,
                evaluator_physical_payload_kg=.55,cases=cases,scope="Two one-shot causal mass fits on the second "
                "development panel transfer. Failed hold fits retain the previous model and fail the overall task.")


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
