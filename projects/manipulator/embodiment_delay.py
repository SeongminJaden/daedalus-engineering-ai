"""Compare current and one-update-old observations in the frozen loaded transfer."""
import hashlib
import json

from .embodiment_control_rate import matched_metrics
from .embodiment_path_replay import COM, PATH_SHA256, ROOT, qualified_designs, replay

CONTROL_SHA256 = "294bbeee36842096e301bf6f45695aa3da264cd24cc78b0cc210c20fda686730"


def study():
    raw = (ROOT/"embodiment-control-rate-v1.json").read_bytes()
    if hashlib.sha256(raw).hexdigest() != CONTROL_SHA256:
        raise ValueError("Control archive digest mismatch")
    prior = json.loads(raw)
    cases = []
    for role,choice,arm,design in qualified_designs():
        control = next(c for c in prior["cases"] if c["role"]==role and c["design_sha256"]==choice["design_sha256"])
        zero = next(r for r in control["runs"] if r["controller_hz"]==96)
        run = replay(arm,design,16,10.,plant_substeps=2,integrator="rk4",observation_delay_updates=1)
        ticks, (delayed_metrics,) = matched_metrics(arm,design,[run])
        if ticks == control["matched_ticks"]:
            zero_metrics = zero["matched_errors"]
        else:
            baseline = replay(arm,design,16,10.,plant_substeps=2,integrator="rk4")
            ticks,(zero_metrics, delayed_metrics) = matched_metrics(arm,design,[baseline,run])
        stamps = [r["observation_timestamp_s"] for r in run["control_trace"]]
        cases.append(dict(role=role,design_sha256=choice["design_sha256"],matched_ticks=ticks,
                          zero_delay_status=zero["status"],zero_delay_clip_counts=zero["clip_counts"],
                          zero_delay_matched_errors=zero_metrics,one_update_matched_errors=delayed_metrics,
                          one_update_status=run["status"],elapsed_s=run["elapsed_s"],
                          stop_joints=run["stop_joints"],clip_counts=run["clip_steps"],
                          first_clip_s=run["first_clip_s"],peak_requested_nm=run["peak_requested_nm"],
                          updates=run["evaluated_steps"],plant_steps=run["evaluated_plant_steps"],
                          first_observation_s=stamps[0],last_observation_s=stamps[-1],
                          tracking_rms_change_m=delayed_metrics["tracking"]["rms_position_m"]-
                                                zero_metrics["tracking"]["rms_position_m"]))
    return dict(schema="daedalus.observation_delay.v1",path_sha256=PATH_SHA256,control_sha256=CONTROL_SHA256,
                controller_hz=96,plant_hz=192,score_hz=48,delay_s=1/96.,duration_s=2.,limits_nm=[10.]*6,
                payload_kg=.5,payload_center_tool_m=COM,kp_s_inv2=36.,kd_s_inv=12.,density_kg_m3=2700.,
                model="Rigid RK4 plant uses current state. Delayed controller uses the previous update's observed position and velocity for inertia, bias and feedback, with the current reference and held applied torque. History is stationary at the initial pose.",
                cases=cases)


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
