"""Four-cell replay of the qualified reverse transfer with the frozen 48-interval adaptation."""
from concurrent.futures import ProcessPoolExecutor
import hashlib
import itertools
import json

import numpy as np
from core.assembly import forward_kinematics, position_jacobian
from .embodiment_encoder_cross import history_digest
from .embodiment_encoder_origin import quantized_history
from .embodiment_history_window import INTERVALS
from .embodiment_hold_dwell import DWELL_TICKS, POSITION_LIMIT_M, SCORE_HZ, SPEED_LIMIT_M_S, dwell
from .embodiment_path_replay import COM, ROOT, qualified_designs, replay, segment_samples
from .embodiment_payload_estimate import estimate
from .embodiment_predictor import predict
from .embodiment_reverse_path import cartesian_reference
from .embodiment_terminal_error import signed_pose_error

REVERSE_SHA256 = "0deddb6ca13333e46eef7ea4ffde4aba9ebeeae7f9acad4dc3d19f35b4987e70"


def reference_transforms(arm,design):
    knots = np.array([r["q_rad"] for r in design["waypoints"]])
    refs = cartesian_reference(96)
    command = [q for i,j,q,_,_ in segment_samples(knots,np.linspace(0.,2.,len(knots)),8)
               if j<8 or i==len(knots)-2]
    out = []
    for q,ref in zip(command,refs):
        target = np.eye(4)
        target[:3,:3],target[:3,3] = ref["rotation_base"],ref["position_base_m"]
        out.append((forward_kinematics(arm,q).tool,target))
    return out


def score(arm,design,run):
    refs = reference_transforms(arm,design)
    trace = [(0,design["waypoints"][0]["q_rad"],np.zeros(6))]
    trace.extend(((s["update"]+1)//2,s["q_rad"],s["qd_rad_s"]) for s in run["control_trace"]
                 if (s["update"]+1)%2==0 and s["plant_steps"]==2)
    transfer,hold = [],[]
    for tick,q,v in trace:
        actual = forward_kinematics(arm,q).tool
        joint_ref,cartesian = refs[min(tick,96)]
        track = signed_pose_error(actual,joint_ref)
        if tick<=96:
            transfer.append(dict(tick=tick,tracking=track,total=signed_pose_error(actual,cartesian)))
        if tick>=96:
            hold.append(dict(tick=tick,time_s=tick/48,**track,
                             speed_m_s=float(np.linalg.norm(position_jacobian(arm,q)@v))))
    metrics = {kind+"_position_rms_m":float(np.sqrt(np.mean([r[kind]["position_norm_m"]**2 for r in transfer])))
               for kind in ("total","tracking")}
    return dict(transfer=dict(**metrics,observation_count=len(transfer),
                              at_2s=transfer[-1] if transfer[-1]["tick"]==96 else None),
                hold_samples=hold,criterion=dwell(hold),at_4s=hold[-1] if hold and hold[-1]["tick"]==192 else None)


def case(key):
    role,phase = key
    raw = (ROOT/"embodiment-reverse-path-v1.json").read_bytes()
    if hashlib.sha256(raw).hexdigest()!=REVERSE_SHA256:
        raise ValueError("Qualified reverse path digest mismatch")
    design = next(r for r in json.loads(raw)["cases"] if r["role"]==role)
    _,choice,arm,_ = next(r for r in qualified_designs() if r[0]==role)
    if not design["qualified"] or choice["design_sha256"]!=design["design_sha256"]:
        raise ValueError("Expected a qualified matching frozen reverse design")
    fit = dict(mass_kg=None,status="hold_not_reached")
    def infer(history):
        samples = history[-(INTERVALS+1):]
        fit.update(estimate(arm,quantized_history(samples,0.,phase),intervals=INTERVALS))
        fit["raw_history_sha256"] = history_digest(samples)
        return fit["mass_kg"] if fit["mass_kg"] is not None else .5
    run = replay(arm,design,16,10.,plant_substeps=2,integrator="rk4",observation_delay_updates=1,
                 predictor=predict,actual_payload_kg=.55,terminal_hold_updates=192,hold_mass_estimator=infer)
    # The controller consumes only joint commands; independent Cartesian scoring uses the reverse reference above.
    outcome = score(arm,design,run)
    passed = (fit["mass_kg"] is not None and run["status"]=="completed" and outcome["at_4s"] is not None
              and outcome["criterion"]["ever_qualified"])
    return dict(role=role,velocity_phase=phase,design_sha256=choice["design_sha256"],fit=fit,
                status=run["status"],elapsed_s=run["elapsed_s"],stop_joints=run["stop_joints"],
                clip_counts=run["clip_steps"],peak_requested_nm=run["peak_requested_nm"],
                minimum_torque_margin_nm=10.-max(run["peak_requested_nm"]),passed_sampled_task=passed,**outcome)


def study():
    keys = list(itertools.product(("candidate","baseline"),(0.,.5)))
    with ProcessPoolExecutor(max_workers=4) as pool:
        cases = list(pool.map(case,keys))
    for a,b in (cases[:2],cases[2:]):
        if a["fit"].get("raw_history_sha256")!=b["fit"].get("raw_history_sha256") or a["transfer"]!=b["transfer"]:
            raise ValueError("Transfer differs before encoder phase is applied")
    return dict(schema="daedalus.reverse_replay.v1",qualified_path_sha256=REVERSE_SHA256,path_id="offset_to_forward",
                transfer_s=2.,hold_s=2.,physical_payload_kg=.55,nominal_payload_kg=.5,payload_center_tool_m=COM,
                controller_hz=96,plant_hz=192,score_hz=SCORE_HZ,estimator_intervals=INTERVALS,position_phase=0.,
                position_step_rad=2*np.pi/4096,velocity_step_rad_s=.01,position_limit_m=POSITION_LIMIT_M,
                speed_limit_m_s=SPEED_LIMIT_M_S,dwell_s=DWELL_TICKS/SCORE_HZ,limits_nm=[10.]*6,
                scope="Reverse direction on the original path family. Frozen adaptation applied separately to each arm's "
                      "delayed observations. Grids affect estimation only. Dwell assessed at 48 Hz.",cases=cases)


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
