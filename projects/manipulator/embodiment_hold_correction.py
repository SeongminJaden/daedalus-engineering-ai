"""Supply the known physical point mass to the delayed predictor and controller at hold onset."""
import hashlib
import json

import numpy as np
from .embodiment_path_replay import COM, PATH_SHA256, ROOT, qualified_designs, replay
from .embodiment_predictor import predict
from .embodiment_terminal_hold import hold_summary

HOLD_SHA256 = "e7fa2da34d08c49dad3321f586e07cf891c461efa0f2eda61a1992af02e89e99"


def study():
    raw = (ROOT/"embodiment-terminal-hold-v1.json").read_bytes()
    if hashlib.sha256(raw).hexdigest()!=HOLD_SHA256:
        raise ValueError("Frozen hold archive digest mismatch")
    archive = json.loads(raw)
    prior = next(c for c in archive["cases"] if c["mode"]=="predicted")
    role, choice, arm, design = next(row for row in qualified_designs() if row[0]=="candidate")
    if choice["design_sha256"]!=archive["design_sha256"]:
        raise ValueError("Frozen candidate mismatch")
    run = replay(arm,design,16,10.,plant_substeps=2,integrator="rk4",observation_delay_updates=1,
                 predictor=predict,actual_payload_kg=.55,terminal_hold_updates=96,hold_model_payload_kg=.55)
    boundary = prior["hold_samples"][0]
    result = hold_summary(arm,design,run,{"terminal":boundary})
    if not result["hold_samples"] or not np.isclose(result["hold_samples"][0]["tool_speed_m_s"],
                                                     boundary["tool_speed_m_s"],rtol=0.,atol=1e-11):
        raise ValueError("Hold boundary speed differs from archived control")
    common = [key for key in ("status","hold_updates","hold_clip_counts","hold_rms_position_m",
                              "last_quarter_mean_signed_position_m","at_3s")]
    return dict(schema="daedalus.hold_model_correction.v1",role=role,design_sha256=choice["design_sha256"],
                control_sha256=HOLD_SHA256,path_sha256=PATH_SHA256,initial_model_payload_kg=.5,
                hold_model_payload_kg=.55,physical_payload_kg=.55,payload_center_tool_m=COM,
                transfer_s=2.,hold_s=1.,controller_hz=96,plant_hz=192,score_hz=48,limits_nm=[10.]*6,
                model="Known mass supplied at t=2 s, immediately used for the predictor replay of the previous "
                      "held torque and for current computed torque. Physical mass and observations continue unchanged.",
                archived_uncorrected={k:prior[k] for k in common},corrected=result)


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
