"""Prespecified 48-interval payload fit versus the archived 24-interval zero-origin hold."""
from concurrent.futures import ProcessPoolExecutor
import hashlib
import json
import math

from .embodiment_encoder_pair import ROOT, estimate, predict, qualified_designs, quantize, replay
from .embodiment_hold_dwell import summarize_extended_hold
from .embodiment_mass_swap import equivalent, source

PHASE_SHA256 = "96d056d7cbb57030627e352e698581dd33d28ff6053da8ff0caadc077d2ebf1e"
INTERVALS = 48


def case(role):
    pair = source()[role]
    return evaluate_window(role,pair,pair["estimation"],lambda rows:quantize(rows,2*math.pi/4096,.01))


def evaluate_window(role,pair,archived_fit,measure):
    _,choice,arm,design = next(r for r in qualified_designs() if r[0]==role)
    if choice["design_sha256"]!=pair["design_sha256"]:
        raise ValueError("Frozen arm identity mismatch")
    fits = {}
    def infer(history):
        measured = measure(history[-(INTERVALS+1):])
        fits["control"] = estimate(arm,measured)
        if not equivalent(fits["control"],archived_fit):
            raise ValueError("Last 24 intervals do not reproduce archived fit")
        fits["longer"] = estimate(arm,measured,intervals=INTERVALS)
        mass = fits["longer"]["mass_kg"]
        return .5 if mass is None else mass
    run = replay(arm,design,16,10.,plant_substeps=2,integrator="rk4",observation_delay_updates=1,
                 predictor=predict,actual_payload_kg=.55,terminal_hold_updates=192,hold_mass_estimator=infer)
    fitted = fits.get("longer",dict(status="hold_not_reached",mass_kg=None))
    result = summarize_extended_hold(pair,fitted["mass_kg"],arm,design,run)
    del result["first_hold_second_matches_archive"]  # The treatment changes at 2 s.
    return dict(**result,control_fit=fits.get("control"),longer_fit=fitted)


def comparison(prior, actual):
    def end(row):
        return next((s for s in row["samples"] if s["tick"]==192),None)
    a,b = end(prior),end(actual)
    verified = actual["transfer_matches_archive"] and actual["control_fit"] is not None
    return dict(role=actual["role"],verified_control=verified,control_at_4s=a,longer_at_4s=b,
                control_criterion=prior["criterion"],longer_criterion=actual["criterion"],
                terminal_error_change_m=(b["position_norm_m"]-a["position_norm_m"]) if verified and a and b else None)


def study():
    raw = (ROOT/"embodiment-phase-dwell-v1.json").read_bytes()
    if hashlib.sha256(raw).hexdigest()!=PHASE_SHA256:
        raise ValueError("Frozen zero-origin hold digest mismatch")
    prior = {r["role"]:r for r in json.loads(raw)["unshifted_cases"]}
    with ProcessPoolExecutor(max_workers=2) as pool:
        cases = list(pool.map(case,("candidate","baseline")))
    return dict(schema="daedalus.history_window.v1",phase_control_sha256=PHASE_SHA256,control_intervals=24,
                evaluated_intervals=INTERVALS,physical_payload_kg=.55,nominal_payload_kg=.5,controller_hz=96,
                plant_hz=192,score_hz=48,position_step_rad=2*math.pi/4096,velocity_step_rad_s=.01,
                position_phase=0.,velocity_phase=0.,transfer_s=2.,hold_s=2.,position_limit_m=.0005,
                speed_limit_m_s=.001,dwell_s=.25,limits_nm=[10.]*6,cases=cases,
                comparisons=[comparison(prior[r["role"]],r) for r in cases],
                scope="One preselected window change. Both windows end at the same last delivered measurement. "
                      "Unassessed fits retain the nominal mass; truncations retain observed samples.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
