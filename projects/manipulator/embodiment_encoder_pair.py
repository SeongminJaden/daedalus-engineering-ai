"""Compare frozen arms on the same transfer and hold with a coarse delayed mass estimator."""
from concurrent.futures import ProcessPoolExecutor
import hashlib
import json
import math

import numpy as np
from core.assembly import forward_kinematics, position_jacobian
from .embodiment_encoder_sensitivity import ROOT, WINDOW, estimate, predict, qualified_designs, quantize, replay
from .embodiment_path_replay import COM, PATH_SHA256
from .embodiment_terminal_error import signed_pose_error, summarize

CROSS_SHA256 = "8337951f798000e77fd4426994b100d8d75c0dd704c2084f246043fe3fbadc37"


def clip_counts(rows):
    return np.sum([row["clipped"] for row in rows],axis=0,dtype=int).tolist() if rows else [0]*6


def phases(arm, design, run):
    trace = run["control_trace"]
    transfer = [r for r in trace if r["start_s"]<2.]
    holding = [r for r in trace if r["start_s"]>=2.]
    reached = bool(transfer) and transfer[-1]["end_s"]==2. and not (
        run["status"]!="completed" and run["elapsed_s"]<=2.)
    path = summarize(arm,design,dict(control_trace=transfer,elapsed_s=min(2.,run["elapsed_s"]),
                     status="completed" if reached else run["status"],clip_steps=clip_counts(transfer)))
    target = forward_kinematics(arm,design["waypoints"][-1]["q_rad"]).tool
    # Score holds at 48 Hz with the state at t=2 included in the RMS.
    samples = []
    for row in trace:
        if row["end_s"]<2. or (row["update"]+1)%2 or row["plant_steps"]!=2:
            continue
        q = row["q_rad"]
        samples.append(dict(time_s=row["end_s"],**signed_pose_error(forward_kinematics(arm,q).tool,target),
                            speed_m_s=float(np.linalg.norm(position_jacobian(arm,q)@row["qd_rad_s"]))))
    final = samples[-1] if samples and samples[-1]["time_s"]==3. and run["status"]=="completed" else None
    return path,dict(samples=len(samples),at_3s=final,clip_counts=clip_counts(holding),
                     rms_position_m=float(np.sqrt(np.mean([s["position_norm_m"]**2 for s in samples]))) if samples else None)


def case(role):
    _,choice,arm,design = next(row for row in qualified_designs() if row[0]==role)
    fit = dict(status="hold_not_reached",mass_kg=None)
    def estimate_mass(history):
        fit.update(estimate(arm,quantize(history[-(WINDOW+1):],2*math.pi/4096,.01)))
        # Preserve the physical outcome even if the mass update cannot be assessed.
        return .5 if fit["mass_kg"] is None else fit["mass_kg"]
    run = replay(arm,design,16,10.,plant_substeps=2,integrator="rk4",observation_delay_updates=1,
                 predictor=predict,actual_payload_kg=.55,terminal_hold_updates=96,hold_mass_estimator=estimate_mass)
    transfer,hold = phases(arm,design,run)
    return dict(role=role,design_sha256=choice["design_sha256"],estimation=fit,status=run["status"],
                elapsed_s=run["elapsed_s"],stop_joints=run["stop_joints"],clip_counts=run["clip_steps"],
                first_clip_s=run["first_clip_s"],peak_requested_nm=run["peak_requested_nm"],
                minimum_torque_margin_nm=float(10.-max(run["peak_requested_nm"])),transfer=transfer,hold=hold)


def study():
    raw = (ROOT/"embodiment-encoder-cross-v1.json").read_bytes()
    if hashlib.sha256(raw).hexdigest()!=CROSS_SHA256:
        raise ValueError("Frozen crossed estimator archive digest mismatch")
    cross = json.loads(raw)
    with ProcessPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(case,("candidate","baseline")))
    prior = next(r for r in cross["cases"] if r["position_bits"]==12 and r["velocity_step_rad_s"]==.01)
    candidate = results[0]
    matches = (candidate["design_sha256"]==cross["design_sha256"] and candidate["hold"]["at_3s"] is not None
               and np.isclose(candidate["estimation"]["mass_kg"],prior["estimation"]["mass_kg"],rtol=0,atol=1e-11)
               and np.isclose(candidate["hold"]["at_3s"]["position_norm_m"],prior["at_3s"]["position_norm_m"],rtol=0,atol=1e-11))
    return dict(schema="daedalus.encoder_pair.v1",path_sha256=PATH_SHA256,cross_sha256=CROSS_SHA256,
                candidate_matches_archived_case=bool(matches),physical_payload_kg=.55,initial_model_kg=.5,
                position_step_rad=2*math.pi/4096,velocity_step_rad_s=.01,payload_center_tool_m=COM,
                limits_nm=[10.]*6,controller_hz=96,plant_hz=192,score_hz=48,delay_updates=1,
                transfer_s=2.,hold_s=1.,scope="Quantized estimator readings only. Each arm supplies its own delayed observations and applied torques. A failed fit retains nominal mass and is recorded.",
                cases=results)


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
