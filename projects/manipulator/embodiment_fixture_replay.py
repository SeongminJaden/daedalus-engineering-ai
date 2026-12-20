"""Frozen zero-origin feedback trial on the first development panel transfer."""
from concurrent.futures import ProcessPoolExecutor
import hashlib
import json

import numpy as np
from core.assembly import forward_kinematics, position_jacobian
from .embodiment_fixture_load import IK_SHA256, MANIFEST_SHA256, ROOT, frozen_arms, load_paths, load_spec, waypoints
from .embodiment_reverse_replay import (INTERVALS, SCORE_HZ, dwell, estimate, history_digest, predict,
                                        quantized_history, replay, signed_pose_error)

LOAD_SHA256 = "c9f16cf5a444003b1e907feb07881b876e59c50ec1878a0a22fabb97aed4226c"
TASK = "panel_rows-01"


def inputs(role, task_id=TASK):
    if task_id not in (TASK, "panel_rows-02"):
        raise ValueError("Only frozen panel development tasks are eligible")
    spec = load_spec((ROOT/"embodiment-task-family-v1.json").read_bytes())
    paths = load_paths((ROOT/"embodiment-fixture-ik-v1.json").read_bytes())
    raw = (ROOT/"embodiment-fixture-load-v1.json").read_bytes()
    if hashlib.sha256(raw).hexdigest() != LOAD_SHA256:
        raise ValueError("Frozen fixture load digest mismatch")
    load = json.loads(raw)
    if load["ik_sha256"] != IK_SHA256 or load["manifest_sha256"] != MANIFEST_SHA256:
        raise ValueError("Frozen source lineage mismatch")
    task, path, row = [next(t for t in data["tasks"] if t["task_id"] == task_id) for data in (spec,paths,load)]
    if (task["split"] != "development" or path["split"] != "development" or
            len({t["task_sha256"] for t in (task,path,row)}) != 1):
        raise ValueError("Expected the matched panel development task")
    design, checked = [next(d for d in t["designs"] if d["role"] == role) for t in (path,row)]
    arms = {r:(choice["design_sha256"],arm) for r,choice,arm in frozen_arms()}
    if ({r:d for r,(d,_) in arms.items()} != spec["designs"] or
            not arms[role][0] == design["design_sha256"] == checked["design_sha256"]):
        raise ValueError("Frozen design identity mismatch")
    if design["kinematics"]["status"] != "pass" or checked["status"] != "pass":
        raise ValueError("Expected passing frozen kinematic and load screens")
    return arms[role][1], task, design


def score(arm, task, design, run, *, transfer_s=2.):
    ends = [(key,task[key]["position_m"],task[key]["extrinsic_xyz_deg"]) for key in ("start","finish")]
    transfer_ticks = round(transfer_s*SCORE_HZ)
    if transfer_ticks <= 0 or transfer_ticks != transfer_s*SCORE_HZ:
        raise ValueError('Transfer must end on a scoring tick')
    reference = waypoints(*ends,transfer_ticks)
    observations = [(0,design["waypoints"][0]["q_rad"],np.zeros(6))]
    observations.extend(((r["update"]+1)//2,r["q_rad"],r["qd_rad_s"]) for r in run["control_trace"]
                        if (r["update"]+1)%2 == 0 and r["plant_steps"] == 2)
    transfer, hold = [], []
    for tick,q,v in observations:
        goal = reference[min(tick,transfer_ticks)]
        target = np.eye(4)
        target[:3,3], target[:3,:3] = goal["position_base_m"],goal["rotation_base"]
        error = signed_pose_error(forward_kinematics(arm,q).tool,target)
        sample = dict(tick=tick,time_s=tick/SCORE_HZ,**error)
        if tick <= transfer_ticks:
            transfer.append(sample)
        if tick >= transfer_ticks:
            hold.append(dict(**sample,speed_m_s=float(np.linalg.norm(position_jacobian(arm,q)@v))))
    rms = lambda key: float(np.sqrt(np.mean([s[key]**2 for s in transfer])))
    endpoints = dict(transfer_end=transfer[-1] if transfer[-1]["tick"]==transfer_ticks else None,
                     hold_end=hold[-1] if hold and hold[-1]["tick"]==transfer_ticks+2*SCORE_HZ else None)
    if transfer_s==2.:
        endpoints=dict(at_2s=endpoints["transfer_end"],at_4s=endpoints["hold_end"])
    return dict(transfer_samples=len(transfer), transfer_position_rms_m=rms("position_norm_m"),
                transfer_orientation_rms_rad=rms("angle_rad"),**endpoints,
                hold_samples=hold,criterion=dwell(hold))


def case(role, velocity_phase=0., task_id=TASK):
    if velocity_phase not in (0., .5):
        raise ValueError("Expected a preregistered velocity grid phase")
    arm,task,design = inputs(role,task_id)
    fit = dict(mass_kg=None,status="hold_not_reached")
    def infer(history):
        samples = history[-(INTERVALS+1):]
        fit.update(estimate(arm,quantized_history(samples,0.,velocity_phase),intervals=INTERVALS))
        fit["raw_history_sha256"] = history_digest(samples)
        return .5 if fit["mass_kg"] is None else fit["mass_kg"]
    run = replay(arm,design,16,10.,plant_substeps=2,integrator="rk4",observation_delay_updates=1,
                 predictor=predict,actual_payload_kg=.55,terminal_hold_updates=192,hold_mass_estimator=infer)
    # The replay's internal legacy Cartesian diagnostics are discarded. Control uses only joint commands.
    outcome = score(arm,task,design,run)
    passed = (fit["mass_kg"] is not None and run["status"]=="completed" and not any(run["clip_steps"])
              and outcome["at_4s"] is not None and outcome["criterion"]["ever_qualified"])
    return dict(role=role,task_sha256=task["task_sha256"],design_sha256=design["design_sha256"],
                kinematic_status="pass",sampled_load_status="pass",status=run["status"],elapsed_s=run["elapsed_s"],
                stop_joints=run["stop_joints"],fit=fit,clip_counts=run["clip_steps"],peak_requested_nm=run["peak_requested_nm"],
                passed_sampled_task=passed,**outcome)


def study():
    with ProcessPoolExecutor(max_workers=2) as pool:
        cases = list(pool.map(case,("candidate","baseline")))
    return dict(schema="daedalus.fixture_replay.v1",task_id=TASK,split="development",manifest_sha256=MANIFEST_SHA256,
                ik_sha256=IK_SHA256,load_sha256=LOAD_SHA256,controller_hz=96,plant_hz=192,score_hz=SCORE_HZ,
                estimator_intervals=INTERVALS,position_phase=0.,velocity_phase=0.,physical_mass_kg=.55,
                initial_model_mass_kg=.5,position_limit_m=.0005,speed_limit_m_s=.001,dwell_s=.25,cases=cases)


if __name__ == "__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
