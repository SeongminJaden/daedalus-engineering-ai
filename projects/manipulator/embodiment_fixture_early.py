"""One-shot causal mass adaptation during the second panel transfer."""
from concurrent.futures import ProcessPoolExecutor
import hashlib
import json

import numpy as np
from .embodiment_fixture_oracle import ROOT, TASK, inputs, predict, replay, score_transfer
from .embodiment_reverse_replay import INTERVALS, estimate, history_digest, quantized_history

ORACLE_SHA256 = "203f6c24cc659a1f81d6359237c270de8af5820976aeefa75198da908f7607f2"
HZ = 96


def fit_first(arm, history, *, intervals=INTERVALS, velocity_phase=0., known_torque=None):
    if type(intervals) is not int or intervals < 1:
        raise ValueError("Expected positive number of complete intervals")
    fields = {"start_s","end_s","q_rad","qd_rad_s","applied_nm"}
    if len(history)!=intervals+1 or any(set(row)!=fields for row in history):
        raise ValueError("Expected only delayed encoders, timestamps and applied commands")
    for i,row in enumerate(history):
        if (abs(row["end_s"]-i/HZ)>1e-12 or abs(row["start_s"]-max(0,i-1)/HZ)>1e-12 or
            not np.isfinite([row["start_s"],row["end_s"]]).all()):
            raise ValueError("First contiguous completed intervals required")
        if i==0:
            if row["applied_nm"] is not None:
                raise ValueError("Initial state has no previous torque")
        else:
            tau=np.asarray(row["applied_nm"])
            if tau.shape!=(6,) or not np.isfinite(tau).all() or np.any(np.abs(tau)>10.):
                raise ValueError("Expected the six previously applied bounded torques")
    result=estimate(arm,quantized_history(history,0.,velocity_phase),intervals=intervals,
                    **({"known_torque":known_torque} if known_torque is not None else {}))
    return dict(**result,raw_history_sha256=history_digest(history),update_index=intervals+1,
                update_s=(intervals+1)/HZ)


def run_transfer(role, intervals):
    arm,task,design=inputs(role,TASK)
    fit=dict(status="update_not_reached",mass_kg=None)
    def infer(history):
        fit.update(fit_first(arm,history,intervals=intervals))
        return .5 if fit["mass_kg"] is None else fit["mass_kg"]
    run=replay(arm,design,16,10.,plant_substeps=2,integrator="rk4",observation_delay_updates=1,
               predictor=predict,actual_payload_kg=.55,early_payload_update=(intervals,infer))
    scores=score_transfer(arm,task,design,run)
    return dict(role=role,design_sha256=design["design_sha256"],task_sha256=task["task_sha256"],
                status=run["status"],clip_counts=run["clip_steps"],peak_requested_nm=run["peak_requested_nm"],
                stop_joints=run["stop_joints"],elapsed_s=run["elapsed_s"],fit=fit,early=scores)


def case(role):
    row=run_transfer(role,INTERVALS)
    raw=(ROOT/"embodiment-fixture-oracle-v1.json").read_bytes()
    if hashlib.sha256(raw).hexdigest()!=ORACLE_SHA256:
        raise ValueError("Frozen comparison digest mismatch")
    controls=next(c for c in json.loads(raw)["cases"] if c["role"]==role)
    if controls["design_sha256"]!=row["design_sha256"] or controls["task_sha256"]!=row["task_sha256"]:
        raise ValueError("Mismatched comparison identity")
    return dict(**row,nominal=controls["nominal"],oracle=controls["oracle"])


def study():
    with ProcessPoolExecutor(max_workers=2) as pool:
        cases=list(pool.map(case,("candidate","baseline")))
    return dict(schema="daedalus.fixture_early.v1",task_id=TASK,split="development",oracle_comparison_sha256=ORACLE_SHA256,
                controller_hz=HZ,plant_hz=192,score_hz=48,velocity_phase=0.,position_phase=0.,initial_model_kg=.5,
                evaluator_physical_payload_kg=.55,estimator_intervals=INTERVALS,observation_delay_updates=1,
                scope="Synthetic transfer only. Initial measured rest state plus 48 delayed end states and "
                      "their previously applied commands. Fit once. An unavailable fit keeps the prior model.",cases=cases)


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
