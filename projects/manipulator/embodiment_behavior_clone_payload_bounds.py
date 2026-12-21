"""Estimate a TCP point mass from two existing pre-approach holds and bounded torque readings."""
import json
import numpy as np
from core.assembly import gravity_vector, joint_torques, position_jacobian
from . import embodiment_behavior_clone_loaded_access as loaded

fb = loaded.fb
SOURCES = {
    "bracket": ("embodiment-behavior-clone-payload-bracket-v1.json", "084f8afe1ab43aef146a1822eadd040bd8ec9c16ed6d468d1643674b61995939"),
    "transition": ("embodiment-behavior-clone-pose-transition-v1.json", "7fedc2aa2b669ef2d52aed506de06e93e8e78b96cdbb9ec1266a5a28c42857be"),
    "sensors": ("embodiment-behavior-clone-elbow-calibration-v1.json", "93636d77c3fb4427fc6f82393a266cdf741599936aa708e1e0aae7f19a03b258"),
}


def identify(sensitivity, corrected_readings, error_nm):
    s, y = np.asarray(sensitivity, float), np.asarray(corrected_readings, float)
    if (s.shape != (2, 2) or y.shape != s.shape or not np.isfinite([s,y]).all() or
            not np.isfinite(error_nm) or error_nm < 0):
        raise ValueError("Two finite holds, two sensor channels and a nonnegative error bound required")
    ds, dy = s[1]-s[0], y[1]-y[0]
    intervals = []
    # Allow a few ulps for background subtraction and differencing synthetic readings.
    rounding_nm = 16*np.finfo(float).eps*np.maximum(1.,np.max(abs(y),axis=0))
    for a, b, allowance in zip(ds, dy, 2*error_nm+rounding_nm, strict=True):
        if a == 0:
            if abs(b) > allowance:
                return dict(status="inconsistent")
            continue
        intervals.append(sorted(((b-allowance)/a, (b+allowance)/a)))
    if not intervals:
        return dict(status="unobservable")
    lower = max(0., max(lo for lo, hi in intervals))
    upper = min(hi for lo, hi in intervals)
    if upper < lower:
        return dict(status="inconsistent")
    axis = int(np.argmax(np.abs(ds)))
    return dict(status="identified", feasible_mass_interval_kg=[float(lower), float(upper)],
                rounding_allowance_nm=rounding_nm.tolist(), strongest_channel=axis, difference_nm_per_kg=ds.tolist(),
                strongest_channel_estimate_kg=float(dy[axis]/ds[axis]),
                maximum_estimate_error_kg=float(2*error_nm/abs(ds[axis])))


def study():
    sources = {k:fb.dynamics.load(*spec) for k,spec in SOURCES.items()}
    _, _, _, _, _, arm, key = loaded.model.source.matched.inputs()
    if any(src["plant_sha256"] != key for src in sources.values()):
        raise ValueError("Changed plant")
    plant_mass = sources["bracket"]["plant_payload_kg"]
    sensor = sources["sensors"]
    channels = ["j2_shoulder", "j3_elbow"]
    axes = [sensor["joint_names"].index(name) for name in channels]
    offsets = np.array([sensor["synthetic_offsets_nm"][k] for k in channels])
    error = sensor["per_reading_noise_bound_nm"]
    transition = sources["transition"]["cases"]["mirrored_positive"]
    holds = []
    for field in ("start_q_rad","end_q_rad"):
        q = transition[field]
        density = loaded.model.source.DENSITY
        tare = joint_torques(arm, q, density)
        physical = joint_torques(arm, q, density, tip_force_n=plant_mass*gravity_vector())
        sensitivity = -(position_jacobian(arm,q).T @ gravity_vector())
        holds.append(dict(q_rad=q, zero_load_torque_nm=tare[axes].tolist(), sensitivity_nm_per_kg=sensitivity[axes].tolist(),
                          sensor_nm=(physical[axes]+offsets).tolist(), min_static_joint_headroom_nm=10.-float(max(abs(physical))),
                          within_travel=arm.within_limits(q,tol=0.)))
    s = np.array([r["sensitivity_nm_per_kg"] for r in holds])
    y = np.array([np.subtract(r["sensor_nm"],r["zero_load_torque_nm"]) for r in holds])
    fit = identify(s,y,error)
    if fit["status"] != "identified":
        raise ValueError("Frozen pose pair did not identify payload")
    # Saturate each column's difference proportionally to its sensitivity.
    perturb = np.array([-1.,1.])[:,None]*error*(s[1]-s[0])/max(abs(s[1]-s[0]))
    witnesses = [dict(sensor_errors_nm=(sign*perturb).tolist(), fit=identify(s,y+sign*perturb,error))
                 for sign in (-1,1)]
    return fb.bc.seal(dict(schema="daedalus.bc_payload_bounds.v1",source_sha256={k:v[1] for k,v in SOURCES.items()},
        split="development",plant_sha256=key,synthetic_payload_kg=plant_mass,channels=channels,holds=holds,
        independent_per_reading_error_nm=error,fit=fit,extreme_readings=witnesses,
        proposed_controller_masses_kg=[r["fit"]["strongest_channel_estimate_kg"] for r in witnesses],
        scope="Fixed mirrored calibration endpoints precede approach. Known arm weights and TCP, stationary Y-up "
              "gravity, independent constant unknown offset per joint. Differencing cancels offsets; each "
              "reading has a bounded additive error. Mass interval intersects both joint constraints and "
              "nonnegative mass. Proposed extremes are forward estimator witnesses. Loaded travel between "
              "holds, hardware bias drift, tracking and dwell with these estimates are untested."))


if __name__ == "__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
