"""Compare held-torque controllers on a common RK4 plant and common observation ticks."""
import json

import numpy as np

from .embodiment_path_replay import (COM, PATH_SHA256, TARGETS, errors, qualified_designs,
                                     replay, segment_samples, waypoints)

PLANT_HZ = 192
SCORE_HZ = 48


def tick_states(run, initial_q):
    """Count integer plant steps so a truncated control interval keeps its actual timestamp."""
    dt = run.get("plant_dt_s", 1/PLANT_HZ)
    if not np.isfinite(dt) or dt <= 0:
        raise ValueError("Invalid integration period")
    stride = round(1/(dt*SCORE_HZ))
    if stride < 1 or abs(stride*dt*SCORE_HZ - 1) > 1e-12:
        raise ValueError("Plant grid must contain every observation tick")
    states = {0:initial_q}
    step = 0
    for item in run["control_trace"]:
        step += item["plant_steps"]
        if step % stride == 0:
            states[step // stride] = item["q_rad"]
    return states


def matched_metrics(arm, design, runs):
    knots = np.array([r["q_rad"] for r in design["waypoints"]])
    states = [tick_states(run, knots[0]) for run in runs]
    ticks = sorted(set.intersection(*(set(s) for s in states)))
    ref = waypoints(TARGETS[0], TARGETS[1], 2*SCORE_HZ)
    times = np.linspace(0.,2.,len(knots))
    n = 2*SCORE_HZ//(len(knots)-1)
    targets = [q for i,j,q,_,_ in segment_samples(knots,times,n) if j < n or i == len(knots)-2]
    summarized = []
    for samples in states:
        err = [errors(arm,samples[k],targets[k],ref[k]) for k in ticks]
        metrics = {}
        for name in err[0]:
            values = np.array([e[name] for e in err])
            metrics[name] = dict(rms_position_m=float(np.sqrt(np.mean(values[:,0]**2))),
                                 peak_position_m=float(values[:,0].max()),
                                 peak_orientation_rad=float(values[:,1].max()))
        summarized.append(metrics)
    return ticks,summarized


def study():
    cases = []
    for role, choice, arm, design in qualified_designs():
        rates = (48,96)
        segments = len(design["waypoints"])-1
        runs = [replay(arm,design,2*hz//segments,10.,plant_substeps=PLANT_HZ//hz,integrator="rk4")
                for hz in rates]
        ticks,metrics = matched_metrics(arm,design,runs)
        summaries = []
        for rate,run,metric in zip(rates,runs,metrics):
            summaries.append(dict(controller_hz=rate,plant_steps_per_update=PLANT_HZ//rate,
                                  status=run["status"], stop_joints=run["stop_joints"],
                                  elapsed_s=run["elapsed_s"], updates=run["evaluated_steps"],
                                  plant_steps=run["evaluated_plant_steps"], clip_counts=run["clip_steps"],
                                  peak_requested_nm=run["peak_requested_nm"], matched_errors=metric))
        cases.append(dict(role=role,design_sha256=choice["design_sha256"], matched_ticks=ticks,runs=summaries))
    return dict(schema="daedalus.control_rate.v1",path_sha256=PATH_SHA256,plant_hz=PLANT_HZ,score_hz=SCORE_HZ,
                duration_s=2.,limits_nm=[10.]*6,payload_kg=.5,payload_center_tool_m=COM,
                kp_s_inv2=36.,kd_s_inv=12.,density_kg_m3=2700.,
                model="RK4 rigid plant and matched computed torque controller. Held applied torque, no friction or contact.",
                scoring="Equal weights on common 48 Hz ticks from rest including both ends for completed runs.",
                cases=cases)


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
