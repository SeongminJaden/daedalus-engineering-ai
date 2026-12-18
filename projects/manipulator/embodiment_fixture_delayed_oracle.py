"""Matched second-panel timing intervention with known payload supplied once during transfer."""
from concurrent.futures import ProcessPoolExecutor
import hashlib
import json

from .embodiment_fixture_early import HZ, INTERVALS, ORACLE_SHA256, ROOT, TASK, history_digest
from .embodiment_fixture_oracle import inputs, predict, replay, score_transfer

EARLY_SHA256 = "4bd46e1f438191eb3753fe49cb4eb4b7023f69f5f905f58d68872385fcb61f5b"
METRICS = ("transfer_position_rms_m","transfer_orientation_rms_rad")


def source():
    raw = (ROOT/"embodiment-fixture-early-v1.json").read_bytes()
    if hashlib.sha256(raw).hexdigest() != EARLY_SHA256:
        raise ValueError("Frozen causal trial archive digest mismatch")
    return json.loads(raw)


def verify_evidence(history, fit):
    if (len(history) != INTERVALS+1 or history[0]["end_s"] != 0.
            or history[-1]["end_s"] != INTERVALS/HZ or fit["update_index"] != INTERVALS+1
            or fit["update_s"] != (INTERVALS+1)/HZ):
        raise ValueError("Delayed intervention requires the same complete pre-update window and tick")
    observed = history_digest(history)
    if observed != fit["raw_history_sha256"]:
        raise ValueError("Pre-update history differs from the corresponding causal trial")
    return observed


def case(role):
    arm,task,design = inputs(role,TASK)
    prior = next(r for r in source()["cases"] if r["role"] == role)
    if prior["task_sha256"] != task["task_sha256"] or prior["design_sha256"] != design["design_sha256"]:
        raise ValueError("Expected matched task and arm")
    observed = []
    def intervene(history):
        if observed:
            raise ValueError("Known mass may be supplied only once")
        observed.append(verify_evidence(history,prior["fit"]))
        return .55
    run = replay(arm,design,16,10.,plant_substeps=2,integrator="rk4",observation_delay_updates=1,
                 predictor=predict,actual_payload_kg=.55,initial_model_payload_kg=.5,
                 early_payload_update=(INTERVALS,intervene))
    measured = score_transfer(arm,task,design,run)
    complete = bool(observed and run["status"]=="completed" and measured["transfer_samples"]==97)
    differences = {k:dict(causal_minus_delayed=prior["early"][k]-measured[k],
                          delayed_minus_initial_oracle=measured[k]-prior["oracle"][k])
                   for k in METRICS} if complete else None
    return dict(role=role,task_sha256=task["task_sha256"],design_sha256=design["design_sha256"],
                status=run["status"],elapsed_s=run["elapsed_s"],stop_joints=run["stop_joints"],
                clip_counts=run["clip_steps"],peak_requested_nm=run["peak_requested_nm"],
                verified_preupdate_history_sha256=observed[0] if observed else None,
                fitted_comparison_mass_kg=prior["fit"]["mass_kg"],causal=prior["early"],
                initial_oracle=prior["oracle"],delayed_oracle=measured,paired_differences=differences)


def study():
    with ProcessPoolExecutor(max_workers=2) as pool:
        cases = list(pool.map(case,("candidate","baseline")))
    return dict(schema="daedalus.fixture_delayed_oracle.v1",split="development",task_id=TASK,
                causal_sha256=EARLY_SHA256,initial_oracle_sha256=ORACLE_SHA256,initial_model_kg=.5,
                oracle_model_kg=.55,physical_payload_kg=.55,update_index=INTERVALS+1,
                update_s=(INTERVALS+1)/HZ,latest_observation_s=INTERVALS/HZ,score_hz=48,
                controller_hz=HZ,plant_hz=192,observation_delay_updates=1,cases=cases,
                scope="Evaluator-only mass substitution on one synthetic transfer. The delayed oracle "
                      "uses the known mass only after the causal trial's evidence window matches.")


if __name__ == "__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
