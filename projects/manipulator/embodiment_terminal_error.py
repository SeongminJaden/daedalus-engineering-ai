"""Terminal signed tool-pose error and sampled tracking RMS on the heavier candidate replay."""
import json

import numpy as np
from scipy.spatial.transform import Rotation

from core.assembly import forward_kinematics
from .embodiment_control_rate import tick_states
from .embodiment_path_replay import COM, PATH_SHA256, qualified_designs, replay, segment_samples
from .embodiment_payload_mismatch import control_cases
from .embodiment_predictor import predict

MISMATCH_SHA256 = "d5fc2a42a32490466bf8f164875bccd037885750ea377cbb85d548e07344780a"


def signed_pose_error(actual, commanded):
    translation = actual[:3,3] - commanded[:3,3]
    rotation = Rotation.from_matrix(actual[:3,:3] @ commanded[:3,:3].T).as_rotvec()
    return dict(position_base_m=translation.tolist(),position_norm_m=float(np.linalg.norm(translation)),
                rotation_vector_base_rad=rotation.tolist(),angle_rad=float(np.linalg.norm(rotation)))


def summarize(arm, design, run):
    knots = np.array([r["q_rad"] for r in design["waypoints"]])
    states = tick_states(run,knots[0])
    ticks = sorted(states)
    subdivisions = 96//(len(knots)-1)
    targets = [q for i,j,q,_,_ in segment_samples(knots,np.linspace(0.,2.,len(knots)),subdivisions)
               if j < subdivisions or i == len(knots)-2]
    samples = [signed_pose_error(forward_kinematics(arm,states[tick]).tool,
                                 forward_kinematics(arm,targets[tick]).tool) for tick in ticks]
    def rms(rows,field):
        return float(np.sqrt(np.mean([s[field]**2 for s in rows])))
    # With an interrupted path every reached tick precedes the planned terminal one.
    before = [s for t,s in zip(ticks,samples) if t < 96]
    return dict(status=run["status"],elapsed_s=run["elapsed_s"],clip_counts=run["clip_steps"],
                matched_ticks=ticks,tracking_rms_position_m=rms(samples,"position_norm_m"),
                tracking_rms_angle_rad=rms(samples,"angle_rad"),preterminal_rms_position_m=rms(before,"position_norm_m"),
                preterminal_rms_angle_rad=rms(before,"angle_rad"),
                terminal=samples[-1] if ticks[-1]==96 and run["status"]=="completed" else None)


def study():
    role,choice,arm,design = next(row for row in qualified_designs() if row[0]=="candidate")
    archived = control_cases("embodiment-payload-mismatch-v1.json",MISMATCH_SHA256)[choice["design_sha256"]]
    cases = []
    for mode,callback in (("stale",None),("predicted",predict)):
        run = replay(arm,design,16,10.,plant_substeps=2,integrator="rk4",observation_delay_updates=1,
                     predictor=callback,actual_payload_kg=.55)
        result = summarize(arm,design,run)
        prior = next(row for row in archived["runs"] if row["mode"]==mode)
        if result["matched_ticks"] != archived["matched_ticks"] or not np.isclose(
                result["tracking_rms_position_m"],prior["errors"]["tracking"]["rms_position_m"],atol=1e-11,rtol=0.):
            raise ValueError("Replayed time grid or RMS disagrees with frozen candidate archive")
        cases.append(dict(mode=mode,**result))
    return dict(schema="daedalus.terminal_error.v1",role=role,design_sha256=choice["design_sha256"],
                path_sha256=PATH_SHA256,payload_mismatch_sha256=MISMATCH_SHA256,physical_payload_kg=.55,
                controller_payload_kg=.5,predictor_payload_kg=.5,payload_center_tool_m=COM,controller_hz=96,
                plant_hz=192,score_hz=48,duration_s=2.,limits_nm=[10.]*6,
                reference="Actual tool minus the joint-interpolated command at each tick, in base axes. "
                          "Principal rotation vector maps commanded orientation to actual. Terminal is the instant the transfer ends.",
                cases=cases)


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
