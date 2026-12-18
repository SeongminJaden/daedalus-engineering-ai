"""Diagnostic known-mass transfer replay on the second development panel row."""
from concurrent.futures import ProcessPoolExecutor
import hashlib
import json

import numpy as np
from core.assembly import forward_kinematics
from .embodiment_fixture_replay import ROOT, inputs, predict, replay, signed_pose_error, waypoints
from .embodiment_fixture_replication import TASK

NOMINAL_SHA256 = "6bbf6cdaee7dd442cc100ac136abea41cdfab74d841ce5b555df0b67fd230b4b"


def source():
    raw = (ROOT/"embodiment-fixture-replication-v1.json").read_bytes()
    if hashlib.sha256(raw).hexdigest() != NOMINAL_SHA256:
        raise ValueError("Frozen nominal replay digest mismatch")
    return json.loads(raw)


def score_transfer(arm,task,design,run):
    ends = [(k,task[k]["position_m"],task[k]["extrinsic_xyz_deg"]) for k in ("start","finish")]
    refs = waypoints(*ends,96)
    positions = [(0,design["waypoints"][0]["q_rad"])]
    positions.extend(((s["update"]+1)//2,s["q_rad"]) for s in run["control_trace"]
                     if (s["update"]+1)%2 == 0 and s["plant_steps"] == 2)
    rows = []
    for tick,q in positions:
        ref = refs[tick]
        target = np.eye(4)
        target[:3,3],target[:3,:3] = ref["position_base_m"],ref["rotation_base"]
        rows.append(dict(tick=tick,time_s=tick/48,**signed_pose_error(forward_kinematics(arm,q).tool,target)))
    return dict(transfer_samples=len(rows),at_2s=rows[-1] if rows[-1]["tick"]==96 else None,
                transfer_position_rms_m=float(np.mean([r["position_norm_m"]**2 for r in rows])**.5),
                transfer_orientation_rms_rad=float(np.mean([r["angle_rad"]**2 for r in rows])**.5))


def case(role):
    arm,task,design = inputs(role,TASK)
    archive = source()
    controls = [r for r in archive["cases"] if r["role"] == role]
    fields = ("transfer_samples","transfer_position_rms_m","transfer_orientation_rms_rad","at_2s")
    if (archive["task_id"] != TASK or sorted(r["velocity_phase"] for r in controls) != [0.,.5] or
        any(r["task_sha256"] != task["task_sha256"] or r["design_sha256"] != design["design_sha256"] for r in controls)
        or any(controls[0][k] != controls[1][k] for k in fields)):
        raise ValueError("Matched frozen nominal transfer required")
    nominal = {k:controls[0][k] for k in fields}
    run = replay(arm,design,16,10.,plant_substeps=2,integrator="rk4",observation_delay_updates=1,
                 predictor=predict,actual_payload_kg=.55,initial_model_payload_kg=.55)
    oracle = score_transfer(arm,task,design,run)
    comparable = run["status"]=="completed" and oracle["transfer_samples"]==nominal["transfer_samples"]==97
    return dict(role=role,design_sha256=design["design_sha256"],task_sha256=task["task_sha256"],
                nominal=nominal,oracle=oracle,status=run["status"],clip_counts=run["clip_steps"],
                stop_joints=run["stop_joints"],elapsed_s=run["elapsed_s"],peak_requested_nm=run["peak_requested_nm"],
                nominal_minus_oracle={k:nominal[k]-oracle[k] if comparable else None for k in fields[1:3]})


def study():
    with ProcessPoolExecutor(max_workers=2) as pool:
        cases=list(pool.map(case,("candidate","baseline")))
    return dict(schema="daedalus.fixture_oracle.v1",task_id=TASK,split="development",nominal_sha256=NOMINAL_SHA256,
                controller_hz=96,plant_rk4_hz=192,predictor_rk4_hz=96,score_hz=48,observation_delay_updates=1,
                physical_payload_kg=.55,nominal_initial_model_kg=.50,oracle_initial_model_kg=.55,limits_nm=[10.]*6,
                transfer_s=2.,scope="Evaluator-only known mass supplied to controller and predictor before motion. "
                "Compare sampled Cartesian transfer errors only; no fit or hold scoring.",cases=cases)


if __name__ == "__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
