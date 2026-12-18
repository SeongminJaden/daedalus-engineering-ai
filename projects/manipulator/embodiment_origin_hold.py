"""Replay the selected zero-position, half-step velocity encoder phase for both frozen arms."""
from concurrent.futures import ProcessPoolExecutor
import hashlib
import json
import math

from .embodiment_encoder_origin import WINDOW, estimate, history_digest, quantized_history
from .embodiment_encoder_pair import COM, ROOT, phases, predict, qualified_designs, replay
from .embodiment_mass_swap import PAIR_SHA256, ROLES, equivalent, source

ORIGIN_SHA256 = "3e4d36b4c2b6f394b93d2a1027de4afbb82b8a642d6d7a209a8066101491c388"


def origin_source(role):
    raw = (ROOT/"embodiment-encoder-origin-v1.json").read_bytes()
    if hashlib.sha256(raw).hexdigest()!=ORIGIN_SHA256:
        raise ValueError("Encoder origin archive digest mismatch")
    return next(r for r in json.loads(raw)["cases"] if r["role"]==role)


def comparison(transfer_matches, hold, control):
    a,b = hold["at_3s"], control["at_3s"]
    if not transfer_matches or a is None or b is None:
        return None
    return dict(position_change_m=a["position_norm_m"]-b["position_norm_m"],
                angle_change_rad=a["angle_rad"]-b["angle_rad"],
                zero_origin_at_3s=b)


def case(role):
    origins = origin_source(role)
    control = source()[role]
    archived_fit = next(f for f in origins["fits"] if f["position_phase"]==0. and f["velocity_phase"]==.5)
    _,choice,arm,design = next(r for r in qualified_designs() if r[0]==role)
    if origins["design_sha256"]!=choice["design_sha256"] or control["design_sha256"]!=choice["design_sha256"]:
        raise ValueError("Frozen arm identity mismatch")
    evidence = dict(status="hold_not_reached",mass_kg=None)
    def fit(history):
        samples = history[-(WINDOW+1):]
        if history_digest(samples)!=origins["history_sha256"]:
            raise ValueError("Pre-hold history differs from encoder-origin archive")
        evidence.update(estimate(arm,quantized_history(samples,0.,.5)))
        if not equivalent(evidence["mass_kg"],archived_fit["mass_kg"]):
            raise ValueError("Half-step fitted mass differs from archived fit")
        return .5 if evidence["mass_kg"] is None else evidence["mass_kg"]
    run = replay(arm,design,16,10.,plant_substeps=2,integrator="rk4",observation_delay_updates=1,
                 predictor=predict,actual_payload_kg=.55,terminal_hold_updates=96,hold_mass_estimator=fit)
    transfer,hold = phases(arm,design,run)
    matches = equivalent(transfer,control["transfer"])
    return dict(role=role,design_sha256=choice["design_sha256"],fit=evidence,
                transfer_matches_zero_origin=matches,transfer=transfer,hold=hold,status=run["status"],
                elapsed_s=run["elapsed_s"],stop_joints=run["stop_joints"],first_clip_s=run["first_clip_s"],
                clip_counts=run["clip_steps"],peak_requested_nm=run["peak_requested_nm"],
                minimum_torque_margin_nm=10.-max(run["peak_requested_nm"]),
                comparison=comparison(matches,hold,control["hold"]))


def study():
    with ProcessPoolExecutor(max_workers=2) as pool:
        cases = list(pool.map(case,ROLES))
    return dict(schema="daedalus.origin_hold.v1",encoder_origin_sha256=ORIGIN_SHA256,zero_origin_sha256=PAIR_SHA256,
                position_phase=0.,velocity_phase=.5,position_step_rad=2*math.pi/4096,velocity_step_rad_s=.01,
                physical_payload_kg=.55,transfer_model_kg=.5,payload_center_tool_m=COM,limits_nm=[10.]*6,
                controller_hz=96,plant_hz=192,score_hz=48,transfer_s=2.,hold_s=1.,
                scope="Selected sensitivity case for the estimator. Each arm reuses its own delayed measurements; "
                      "the shifted grid affects the fitted mass used by the predictor and controller at hold onset.",cases=cases)


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
