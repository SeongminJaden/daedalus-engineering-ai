"""Fit one point payload mass from causal encoder and applied torque history at hold onset."""
import hashlib
import json

import numpy as np
from .embodiment_path_replay import COM, ROOT, inverse_dynamics, point_terms, qualified_designs, replay
from .embodiment_predictor import predict
from .embodiment_terminal_hold import hold_summary

KNOWN_SHA256 = "68611e9f0a8e99b1397675f1c9b9436dc8cb1d6be91a52f4f54e798debeec6ca"
WINDOW = 24


def estimate(arm, history, *, intervals=WINDOW, sum_over_time=False, known_torque=None):
    """Fit affine inverse-dynamics torque at interval midpoints with known point location."""
    if type(intervals) is not int or intervals < 1:
        raise ValueError("Specify a positive integer count of complete intervals")
    samples = history[-(intervals+1):]
    if len(samples)<intervals+1:
        return dict(status="insufficient_history",mass_kg=None)
    observations, slopes = [], []
    for left,right in zip(samples,samples[1:]):
        dt = right["end_s"]-left["end_s"]
        if not np.isfinite(dt) or dt<=0 or abs(left["end_s"]-right["start_s"])>1e-12:
            raise ValueError("Encoder and applied torque intervals must be contiguous")
        q = .5*(np.array(left["q_rad"])+right["q_rad"])
        v = .5*(np.array(left["qd_rad_s"])+right["qd_rad_s"])
        a = np.subtract(right["qd_rad_s"],left["qd_rad_s"])/dt
        empty = inverse_dynamics(arm,q,v,a,2700.)
        if known_torque is not None:
            empty = empty + known_torque(arm,q,v,a)
        m,g,c = point_terms(arm,q,v,1.,COM)
        slopes.append(m@a+g+c)
        observations.append(np.array(right["applied_nm"])-empty)
    if sum_over_time:
        # Divide both time integrals by duration to preserve the torque-based sensitivity threshold.
        durations = np.diff([r["end_s"] for r in samples])
        x = np.average(slopes,axis=0,weights=durations)
        y = np.average(observations,axis=0,weights=durations)
    else:
        x,y = np.ravel(slopes), np.ravel(observations)
    if not np.isfinite(x).all() or not np.isfinite(y).all():
        raise ValueError("Nonfinite payload estimation evidence")
    sensitivity = float(np.sqrt(np.mean(x*x)))
    base = dict(intervals=intervals,first_sample_s=samples[0]["end_s"],last_sample_s=samples[-1]["end_s"],
                rms_sensitivity_nm_per_kg=sensitivity)
    if sensitivity<1e-3:
        return dict(**base,status="insufficient_torque_sensitivity",mass_kg=None)
    raw = float((x@y)/(x@x))
    mass = float(np.clip(raw,0.,2.))
    return dict(**base,status="at_search_bound" if mass!=raw or mass in (0.,2.) else "interior",
                mass_kg=mass,unbounded_estimate_kg=raw,residual_rms_nm=float(np.sqrt(np.mean((y-mass*x)**2))))


def study():
    raw = (ROOT/"embodiment-hold-correction-v1.json").read_bytes()
    if hashlib.sha256(raw).hexdigest()!=KNOWN_SHA256:
        raise ValueError("Known-mass comparison digest mismatch")
    known = json.loads(raw)
    role, choice, arm, design = next(row for row in qualified_designs() if row[0]=="candidate")
    estimate_record = {}
    def fit(history):
        estimate_record.update(estimate(arm, history))
        if estimate_record["mass_kg"] is None:
            raise ValueError("Insufficient observations for hold correction")
        return estimate_record["mass_kg"]
    run = replay(arm,design,16,10.,plant_substeps=2,integrator="rk4",observation_delay_updates=1,
                 predictor=predict,actual_payload_kg=.55,terminal_hold_updates=96,hold_mass_estimator=fit)
    corrected = known["corrected"]
    result = hold_summary(arm,design,run,{"terminal":corrected["hold_samples"][0]})
    return dict(schema="daedalus.estimated_hold_payload.v1",role=role,design_sha256=choice["design_sha256"],
                known_sha256=KNOWN_SHA256,ground_truth_simulated_kg=.55,prior_model_kg=.5,
                search_interval_kg=[0.,2.],minimum_rms_sensitivity_nm_per_kg=.001,
                estimator="Scalar least squares from six signed output torques per interval. Midpoint encoders and finite-difference acceleration. Known point location and rigid arm, synthetic noiseless encoders.",
                estimation=estimate_record,estimated_hold=result,known_mass_at_3s=corrected["at_3s"],
                prior_mass_at_3s=known["archived_uncorrected"]["at_3s"])


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
