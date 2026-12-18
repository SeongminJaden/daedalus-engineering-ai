"""Extend half-phase holds and score a predeclared sampled position/speed dwell."""
from concurrent.futures import ProcessPoolExecutor
import hashlib
import json

import numpy as np
from core.assembly import forward_kinematics, position_jacobian
from .embodiment_encoder_pair import ROOT, phases, predict, qualified_designs, replay
from .embodiment_mass_swap import ROLES, equivalent
from .embodiment_terminal_error import signed_pose_error

CONTROL_SHA256 = "f8c5529b09d889014259cc49916d364f4314545cae10025b470ba6bcc07a573f"
SCORE_HZ = 48
DWELL_TICKS = 12
POSITION_LIMIT_M = .0005
SPEED_LIMIT_M_S = .001


def dwell(rows):
    first_entry = first_confirmed = first_residence = start = previous = None
    longest = 0
    exits_after_confirmation = []
    for row in rows:
        tick = row["tick"]
        if previous is not None and tick <= previous:
            raise ValueError("Hold observation ticks must strictly increase")
        if previous is not None and tick!=previous+1:
            start = None
        if row["position_norm_m"]<=POSITION_LIMIT_M and row["speed_m_s"]<=SPEED_LIMIT_M_S:
            if first_entry is None:
                first_entry = tick
            if start is None:
                start = tick
            longest = max(longest,tick-start)
            if tick-start>=DWELL_TICKS and first_confirmed is None:
                first_confirmed,first_residence = tick,start
        else:
            if start is not None and first_confirmed is not None:
                exits_after_confirmation.append(tick/SCORE_HZ)
            start = None
        previous = tick
    def seconds(tick):
        return None if tick is None else tick/SCORE_HZ
    return dict(first_entry_s=seconds(first_entry),first_qualifying_interval_start_s=seconds(first_residence),
                first_confirmed_s=seconds(first_confirmed),ever_qualified=first_confirmed is not None,
                longest_observed_residence_s=longest/SCORE_HZ,observed_exits_after_confirmation_s=exits_after_confirmation,
                last_sample_finishes_dwell=bool(start is not None and previous-start>=DWELL_TICKS))


def source():
    raw = (ROOT/"embodiment-origin-hold-v1.json").read_bytes()
    if hashlib.sha256(raw).hexdigest()!=CONTROL_SHA256:
        raise ValueError("Shifted hold archive digest mismatch")
    return {r["role"]:r for r in json.loads(raw)["cases"]}


def case(role):
    prior = source()[role]
    return extended_hold(prior, prior["fit"]["mass_kg"])


def extended_hold(prior, mass):
    """Extend a verified first-second control using the supplied hold mass."""
    role = prior["role"]
    if mass is None or not np.isfinite(mass) or mass < 0:
        raise ValueError("Expected a finite fitted mass")
    _,choice,arm,design = next(r for r in qualified_designs() if r[0]==role)
    if choice["design_sha256"]!=prior["design_sha256"]:
        raise ValueError("Frozen arm mismatch")
    run = replay(arm,design,16,10.,plant_substeps=2,integrator="rk4",observation_delay_updates=1,
                 predictor=predict,actual_payload_kg=.55,terminal_hold_updates=192,hold_model_payload_kg=mass)
    return summarize_extended_hold(prior,mass,arm,design,run)


def summarize_extended_hold(prior,mass,arm,design,run):
    trace = run["control_trace"]
    first_second = [r for r in trace if r["end_s"]<=3.]
    prior_status = "completed" if run["elapsed_s"]>3. else run["status"]
    transfer,first_hold = phases(arm,design,{**run,"control_trace":first_second,"elapsed_s":min(3.,run["elapsed_s"]),"status":prior_status})
    goal = forward_kinematics(arm,design["waypoints"][-1]["q_rad"]).tool
    samples = []
    for r in trace:
        index = r["update"]+1
        if index<192 or index%2 or r["plant_steps"]!=2:
            continue
        q = r["q_rad"]
        samples.append(dict(tick=index//2,time_s=r["end_s"],**signed_pose_error(forward_kinematics(arm,q).tool,goal),
                            speed_m_s=float(np.linalg.norm(position_jacobian(arm,q)@r["qd_rad_s"]))))
    return dict(role=prior["role"],design_sha256=design["design_sha256"],mass_kg=mass,status=run["status"],
                elapsed_s=run["elapsed_s"],stop_joints=run["stop_joints"],clip_counts=run["clip_steps"],
                minimum_torque_margin_nm=10.-max(run["peak_requested_nm"]),transfer_matches_archive=equivalent(transfer,prior["transfer"]),
                first_hold_second_matches_archive=equivalent(first_hold,prior["hold"]),samples=samples,criterion=dwell(samples))


def study():
    with ProcessPoolExecutor(max_workers=2) as pool:
        cases = list(pool.map(case,ROLES))
    return dict(schema="daedalus.hold_dwell.v1",control_sha256=CONTROL_SHA256,transfer_s=2.,hold_s=2.,
                position_limit_m=POSITION_LIMIT_M,speed_limit_m_s=SPEED_LIMIT_M_S,dwell_s=DWELL_TICKS/SCORE_HZ,
                score_hz=SCORE_HZ,controller_hz=96,plant_hz=192,limits_nm=[10.]*6,
                physical_payload_kg=.55,initial_model_kg=.5,scope="Exploratory thresholds at consecutive 48 Hz samples. "
                "Times are measured from the start of transfer. The criterion uses tool position and linear speed.",
                cases=cases)


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
