"""Extend each verified second-station 12-interval transfer with an unchanged-model hold."""
from concurrent.futures import ProcessPoolExecutor
import hashlib
import json
import math

from .embodiment_fixture_early import HZ, ROOT, TASK, fit_first, history_digest, inputs, predict, replay
from .embodiment_fixture_quarter import WINDOW
from .embodiment_fixture_replay import score

QUARTER_SHA256 = "eb709c7652986e8a3a7d7fea7c7765af1fc7195983adbf1ffb1201daf4a9c59a"
HOLD_TICK = 2*HZ


def source():
    raw = (ROOT/"embodiment-fixture-quarter-v1.json").read_bytes()
    if hashlib.sha256(raw).hexdigest() != QUARTER_SHA256:
        raise ValueError("Frozen 12-interval trial digest mismatch")
    return json.loads(raw)


def delayed_hold_evidence(trace):
    if len(trace) < HOLD_TICK:
        return None
    # At tick 192 the observation is tick 191. Use the same 49 end-state rows a delayed estimator receives.
    eligible = trace[HOLD_TICK-50:HOLD_TICK-1]
    for i,row in enumerate(eligible,start=HOLD_TICK-50):
        if (row["update"] != i or row["plant_steps"] != 2
                or not math.isclose(row["start_s"],i/HZ,rel_tol=0,abs_tol=1e-12)
                or not math.isclose(row["end_s"],(i+1)/HZ,rel_tol=0,abs_tol=1e-12)):
            raise ValueError("Pre-hold evidence requires contiguous complete delayed observations")
    return dict(intervals=48,observation_count=len(eligible),hold_update_index=HOLD_TICK,
                first_observation_s=eligible[0]["end_s"],last_observation_s=eligible[-1]["end_s"],
                raw_history_sha256=history_digest(eligible))


def verify(prior,fit,outcome):
    if fit != prior["fit"]:
        raise ValueError("Early fit or pre-update evidence differs from frozen transfer")
    if any(outcome[field] != value for field,value in prior["early"].items()):
        raise ValueError("Transfer scores differ from frozen short-window trial")


def case(role):
    prior = next(r for r in source()["cases"] if r["role"] == role)
    arm, task, design = inputs(role,TASK)
    if (task["task_sha256"],design["design_sha256"]) != (prior["task_sha256"],prior["design_sha256"]):
        raise ValueError("Matched station and arm required")
    fit = dict(status="update_not_reached",mass_kg=None)
    def infer(history):
        fit.update(fit_first(arm,history,intervals=WINDOW))
        return .5 if fit["mass_kg"] is None else fit["mass_kg"]
    run = replay(arm,design,16,10.,plant_substeps=2,integrator="rk4",observation_delay_updates=1,
                 predictor=predict,actual_payload_kg=.55,early_payload_update=(WINDOW,infer),
                 terminal_hold_updates=192)
    outcome = score(arm,task,design,run)
    verify(prior,fit,outcome)
    passed = (run["status"]=="completed" and not any(run["clip_steps"]) and fit["mass_kg"] is not None
              and outcome["at_4s"] is not None and outcome["criterion"]["ever_qualified"])
    return dict(role=role,task_sha256=task["task_sha256"],design_sha256=design["design_sha256"],fit=fit,
                transfer_and_fit_verified=True,prehold_evidence=delayed_hold_evidence(run["control_trace"]),
                status=run["status"],elapsed_s=run["elapsed_s"],stop_joints=run["stop_joints"],
                clip_counts=run["clip_steps"],peak_requested_nm=run["peak_requested_nm"],
                passed_sampled_task=passed,**outcome)


def study():
    with ProcessPoolExecutor(max_workers=2) as pool:
        cases = list(pool.map(case,("candidate","baseline")))
    return dict(schema="daedalus.fixture_quarter_hold.v1",split="development",task_id=TASK,quarter_sha256=QUARTER_SHA256,
                controller_hz=HZ,plant_hz=192,score_hz=48,observation_delay_updates=1,early_intervals=WINDOW,
                position_phase=0.,velocity_phase=0.,transfer_s=2.,hold_s=2.,position_limit_m=.0005,
                speed_limit_m_s=.001,dwell_s=.25,initial_model_kg=.5,evaluator_physical_payload_kg=.55,
                scope="One early fit retained through the hold. A pre-hold evidence digest is recorded for comparison. "
                      "No second fit or model update is applied.",cases=cases)


if __name__ == "__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
