"""Continue the loaded candidate transfer for a one-second fixed-posture hold."""
import hashlib
import json

import numpy as np
from core.assembly import forward_kinematics, position_jacobian
from .embodiment_path_replay import COM, PATH_SHA256, ROOT, qualified_designs, replay
from .embodiment_predictor import predict
from .embodiment_terminal_error import signed_pose_error

TERMINAL_SHA256 = "23e3a10bda3b0a883601dfcbefb3de3ee040dd5d056678a7e099d026ca1f9b46"


def hold_summary(arm, design, run, prior):
    goal = forward_kinematics(arm,design["waypoints"][-1]["q_rad"]).tool
    samples = []
    for row in run["control_trace"]:
        # The 2 s boundary is the initial sample for a hold commanded immediately after it.
        if row["end_s"] < 2. or (row["update"]+1)%2 or row["plant_steps"]!=2:
            continue
        q,v = row["q_rad"],row["qd_rad_s"]
        err = signed_pose_error(forward_kinematics(arm,q).tool,goal)
        samples.append(dict(time_s=row["end_s"], tool_speed_m_s=float(np.linalg.norm(position_jacobian(arm,q)@v)),**err))
    if samples:
        for field in ("position_base_m","rotation_vector_base_rad"):
            if not np.allclose(samples[0][field],prior["terminal"][field],atol=1e-11,rtol=0.):
                raise ValueError("Transfer boundary differs from archived candidate")
    tail = [s for s in samples if s["time_s"] >= 2.75]
    hold_rows = [row for row in run["control_trace"] if row["start_s"] >= 2.]
    clips = np.sum([row["clipped"] for row in hold_rows],axis=0,dtype=int).tolist() if hold_rows else [0]*6
    return dict(status=run["status"],elapsed_s=run["elapsed_s"],hold_updates=len(hold_rows),
                hold_clip_counts=clips,stop_joints=run["stop_joints"],hold_samples=samples,
                hold_rms_position_m=float(np.sqrt(np.mean([r["position_norm_m"]**2 for r in samples]))) if samples else None,
                last_quarter_mean_signed_position_m=np.mean([s["position_base_m"] for s in tail],axis=0).tolist() if tail else None,
                at_3s=samples[-1] if samples and samples[-1]["time_s"]==3. else None)


def study():
    raw = (ROOT/"embodiment-terminal-error-v1.json").read_bytes()
    if hashlib.sha256(raw).hexdigest()!=TERMINAL_SHA256:
        raise ValueError("Frozen terminal error digest mismatch")
    archive = json.loads(raw)
    role, choice, arm, design = next(row for row in qualified_designs() if row[0]=="candidate")
    if choice["design_sha256"]!=archive["design_sha256"]:
        raise ValueError("Frozen candidate mismatch")
    cases = []
    for mode,predictor in (("stale",None),("predicted",predict)):
        run = replay(arm,design,16,10.,plant_substeps=2,integrator="rk4",observation_delay_updates=1,
                     predictor=predictor,actual_payload_kg=.55,terminal_hold_updates=96)
        prior = next(c for c in archive["cases"] if c["mode"]==mode)
        cases.append(dict(mode=mode,**hold_summary(arm,design,run,prior)))
    return dict(schema="daedalus.terminal_hold.v1",role=role,design_sha256=choice["design_sha256"],
                path_sha256=PATH_SHA256,terminal_sha256=TERMINAL_SHA256,transfer_s=2.,hold_s=1.,
                controller_hz=96,plant_hz=192,score_hz=48,physical_payload_kg=.55,
                controller_payload_kg=.5,predictor_payload_kg=.5,payload_center_tool_m=COM,limits_nm=[10.]*6,
                model="One continuous replay with held final joint-position command, zero commanded velocity and acceleration. "
                      "Retains physical state, prior observation, and last applied torque. Finite hold observation.",cases=cases)


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
