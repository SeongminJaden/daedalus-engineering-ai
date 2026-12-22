"""Check time-scaled prescribed approaches to frozen aligned inspection starts."""
import json
import math
import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_development_aligned as aligned
from . import embodiment_behavior_clone_pose_transition as transition
from .embodiment_transfer_fixture import load

SOURCE = ("embodiment-development-aligned-v1.json","39acb5050dfb9821cfd75e28c8bd0b8182a36bb2a567c012ed5275946b95a41d")


def required_duration(travel):
    return max(1.875*travel, math.sqrt(10*travel/(math.sqrt(3)*8)))


def study():
    parent = load(*SOURCE)
    start = np.array(aligned.SEED)
    travels = [float(np.max(abs(start-c["initial_ik"]["retarget_q_rad"]))) for c in parent["cases"]]
    ticks = math.ceil(max(map(required_duration,travels))/.05)
    duration = ticks*.05
    intervals = ticks*5
    rows=[]
    for c,travel in zip(parent["cases"],travels):
        arm=aligned._changed_forearm_length(aligned.build_arm(),c["forearm_change_m"])
        initial=c["rollout"][0]
        end=np.array(c["initial_ik"]["retarget_q_rad"])
        if initial["design_sha256"]!=aligned._digest(arm.model_dump(mode="json")) or initial["q_rad"]!=end.tolist() or any(initial["qd_rad_s"]):
            raise ValueError("Changed design or handoff state")
        result=transition.assess(arm,start,end,duration=duration,intervals=intervals)
        error=math.dist(forward_kinematics(arm,end).tool_position(),parent["target_base_m"])
        speed=1.875*travel/duration
        acceleration=10*travel/(math.sqrt(3)*duration**2)
        rows.append(dict(forearm_change_m=c["forearm_change_m"],design_sha256=initial["design_sha256"],
                         aligned_run_id=initial["run_id"],required_duration_s=required_duration(travel),
                         peak_speed_rad_s=speed,peak_acceleration_rad_s2=acceleration,goal_error_m=error,
                         approach_passes=result["passes_primary"] and speed<=1 and acceleration<=8 and error<=1e-6,
                         screen=result))
    result=dict(schema="daedalus.inspection_approach.v1",source_sha256=SOURCE[1],duration_s=duration,
                sample_count=intervals+1,dt_s=duration/intervals,cases=rows,
                scope="Common joint rest start; Cartesian start positions vary by design. Rest-to-rest unwrapped joint quintic to frozen task-entry position and velocity. Shortest common 50 ms multiple satisfying analytic 1 rad/s and 8 rad/s² caps for these direct paths. Inverse dynamics and clearance sampled at 100 Hz. Y=0 ground, vertical pedestal, moving outer stock boxes; local +X base reported separately. Adjacent links, mounts, cables, feedback and continuous swept clearance unassessed.")
    return dict(result,content_sha256=aligned._digest(result))


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
