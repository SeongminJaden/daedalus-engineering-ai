"""Quantize delayed estimator readings only and replay the resulting mass correction."""
import hashlib
import json
import math

import numpy as np

from .embodiment_payload_estimate import ROOT, WINDOW, estimate, hold_summary, predict, qualified_designs, replay

CONTROL_SHA256 = "4d99e84c42926ac95abb305e3634c10ce6d1eacd37d77b55fe1c524e3b144d43"


def quantize(history, position_step_rad, velocity_step_rad_s):
    steps = (position_step_rad,velocity_step_rad_s)
    if any(not math.isfinite(s) or s<=0 for s in steps):
        raise ValueError("Encoder steps must be positive and finite")
    return [dict(row, **{field:(np.rint(np.asarray(row[field])/s)*s).tolist()
                         for field,s in zip(("q_rad","qd_rad_s"),steps)}) for row in history]


def study():
    raw = (ROOT/"embodiment-payload-estimate-v1.json").read_bytes()
    if hashlib.sha256(raw).hexdigest()!=CONTROL_SHA256:
        raise ValueError("Unquantized control digest mismatch")
    control = json.loads(raw)
    role,choice,arm,design = next(row for row in qualified_designs() if row[0]=="candidate")
    if choice["design_sha256"]!=control["design_sha256"]:
        raise ValueError("Frozen candidate mismatch")
    estimates = []
    def fit(history):
        history = history[-(WINDOW+1):]
        estimates.append(dict(mode="unquantized",**estimate(arm,history)))
        for bits,velocity_step in ((16,.001),(12,.01)):
            step = 2*math.pi/(2**bits)
            measured = quantize(history,step,velocity_step)
            estimates.append(dict(mode=f"{bits}_bit",position_step_rad=step,velocity_step_rad_s=velocity_step,
                                  **estimate(arm,measured)))
        if not np.isclose(estimates[0]["mass_kg"],control["estimation"]["mass_kg"],atol=1e-11,rtol=0):
            raise ValueError("Pre-hold samples disagree with unquantized archive")
        if estimates[-1]["mass_kg"] is None:
            raise ValueError("Insufficient quantized sensitivity")
        return estimates[-1]["mass_kg"]
    run = replay(arm,design,16,10.,plant_substeps=2,integrator="rk4",observation_delay_updates=1,
                 predictor=predict,actual_payload_kg=.55,terminal_hold_updates=96,hold_mass_estimator=fit)
    previous = control["estimated_hold"]
    result = hold_summary(arm,design,run,{"terminal":previous["hold_samples"][0]})
    delta = None
    if result["at_3s"] is not None:
        delta = result["at_3s"]["position_norm_m"]-previous["at_3s"]["position_norm_m"]
    return dict(schema="daedalus.encoder_sensitivity.v1",control_sha256=CONTROL_SHA256,design_sha256=choice["design_sha256"],
                role=role,ground_truth_simulated_kg=.55,initial_model_kg=.5,estimates=estimates,hold_mass_source="12_bit",
                unquantized_at_3s=previous["at_3s"],quantized_hold=result,change_terminal_position_norm_m=delta,
                model="Quantization acts only on delayed position and separately measured velocity in the mass estimator. "
                      "Each is rounded to the nearest zero-origin grid value with ties to even, without wrap. Applied torques, timestamps and servo observations are unchanged. "
                      "One 12-bit estimate drives the hold. The 16-bit result is an estimate-only comparison.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
