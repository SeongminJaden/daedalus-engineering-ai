"""Predict one stale observation forward with one RK4 step and the previous applied torque."""
import hashlib
import json
import numpy as np

from .embodiment_control_rate import matched_metrics
from .embodiment_path_replay import COM, PATH_SHA256, ROOT, qualified_designs, replay, rk4_step

DELAY_SHA256 = "52e583aa70ff8b087c62c4708a3c09e783229741eb478b9cebf1b61c11239edd"


def predict(q, v, previous_applied, dt, model_terms):
    def acceleration(q_stage, v_stage):
        inertia, bias = model_terms(q_stage,v_stage)
        return np.linalg.solve(inertia,previous_applied-bias)
    return rk4_step(q,v,dt,acceleration(q,v),acceleration)


def study():
    raw = (ROOT/"embodiment-delay-v1.json").read_bytes()
    if hashlib.sha256(raw).hexdigest()!=DELAY_SHA256:
        raise ValueError("Delay control archive digest mismatch")
    prior = json.loads(raw)
    cases = []
    for role, choice, arm, design in qualified_designs():
        control = next(c for c in prior["cases"] if c["role"]==role and c["design_sha256"]==choice["design_sha256"])
        run = replay(arm,design,16,10.,plant_substeps=2,integrator="rk4",observation_delay_updates=1,predictor=predict)
        ticks,(metric,) = matched_metrics(arm,design,[run])
        comparable = ticks == control["matched_ticks"]
        comparisons = None
        if comparable:
            rms = metric["tracking"]["rms_position_m"]
            comparisons = dict(change_from_zero_delay_m=rms-control["zero_delay_matched_errors"]["tracking"]["rms_position_m"],
                               change_from_uncompensated_delay_m=rms-control["one_update_matched_errors"]["tracking"]["rms_position_m"])
        cases.append(dict(role=role,design_sha256=choice["design_sha256"],matched_ticks=ticks,
                          status=run["status"],stop_joints=run["stop_joints"],elapsed_s=run["elapsed_s"],
                          updates=run["evaluated_steps"],plant_steps=run["evaluated_plant_steps"],
                          clip_counts=run["clip_steps"],first_clip_s=run["first_clip_s"],
                          peak_requested_nm=run["peak_requested_nm"],errors=metric,
                          archived_controls_cover_same_ticks=comparable,tracking_comparison=comparisons))
    return dict(schema="daedalus.delay_predictor.v1",path_sha256=PATH_SHA256,delay_control_sha256=DELAY_SHA256,
                controller_hz=96,plant_hz=192,predictor_hz=96,score_hz=48,delay_s=1/96,duration_s=2.,
                limits_nm=[10.]*6,payload_kg=.5,payload_center_tool_m=COM,kp_s_inv2=36.,kd_s_inv=12.,density_kg_m3=2700.,
                model="Predictor integrates the stale measured state over the last hold using the recorded clipped torque. "
                      "Both models use the same rigid mechanics. Predictor uses one RK4 step, plant uses two. "
                      "Before the first command, known stationary history is used.",cases=cases)


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
