"""Sequential six-dimensional IK on one synthetic development inspection staircase.

The permitted XYZ demo supplies positions and timestamps only. Four authored absolute
rotation vectors define a new task overlay, in radians about base X; they are neither
observations nor learned actions. A rest-to-rest joint quintic between accepted knots
defines the speed and acceleration screen. Entry at the first solved pose is assumed;
Cartesian pose between knots, collision, actuator torque and hardware are unassessed.
"""
import json
import math

import numpy as np
from scipy.spatial.transform import Rotation
from . import embodiment_demo_ik_schedule as source
from .embodiment_independent_pose_route import solve_seeded
from .embodiment_pose import POS_TOL, ANG_TOL

ROTATIONS = ((0.,0.,0.),(.03,0.,0.),(.06,0.,0.),(.09,0.,0.))
SPEED, ACC = 1.,8.


def quintic_interval(q0,q1,dt):
    if not math.isfinite(dt) or dt<=0:
        raise ValueError("Positive finite interval required")
    travel=np.abs(np.subtract(q1,q0))
    speed=1.875*travel/dt
    acceleration=(10/math.sqrt(3))*travel/dt**2
    return dict(duration_s=dt,peak_abs_speed_rad_s=speed.tolist(),
                peak_abs_acceleration_rad_s2=acceleration.tolist(),
                speed_pass=bool(max(speed)<=SPEED),acceleration_pass=bool(max(acceleration)<=ACC))


def solve_knots(arm,knots):
    seed=list(source.demo.SEED)
    records=[]
    for i,k in enumerate(knots):
        row=dict(knot=i,target_sha256=source.demo._digest(k),solution=None,preceding_interval=None)
        records.append(row)
        if seed is None:
            row["status"]="blocked_after_failed_knot"
            continue
        sol=solve_seeded(arm,k["xyz_m"],Rotation.from_rotvec(k["rotation_vector_rad"]).as_matrix(),seed)
        row["solution"]=sol
        if sol["within_limits"] and sol["position_error_m"]<=POS_TOL and sol["orientation_error_rad"]<=ANG_TOL:
            if i:
                row["preceding_interval"]=quintic_interval(seed,sol["q_rad"],k["t_s"]-knots[i-1]["t_s"])
            row["status"]="accepted"
            seed=sol["q_rad"]
        else:
            row["status"]="ik_failed"
            seed=None
    return records


def study():
    doc,sha=source.demo.load_demo(source.DATA/source.SOURCE,"development")
    if sha!=source.SOURCE_HASH or "kinematic_rollout" not in doc["permitted_use"]:
        raise ValueError("Incompatible demonstration")
    knots=[dict(t_s=s["t"],xyz_m=s["xyz"],rotation_vector_rad=list(rot))
           for s,rot in zip(doc["samples"],ROTATIONS,strict=True)]
    cases=[]
    for change in (-.02,0.):
        arm=source.demo._changed_forearm_length(source.demo.build_arm(),change)
        cases.append(dict(change_m=change,design_sha256=source.demo._digest(arm.model_dump(mode="json")),
                          records=solve_knots(arm,knots)))
    return dict(schema="daedalus.demo_pose_schedule.v1",scope=__doc__,source_sha256=sha,
                split=doc["split"],demo_id=doc["demo_id"],permitted_use=doc["permitted_use"],
                frame=doc["frame"],orientation="active tool-to-base rotation from exponential coordinates",
                knots=knots,knots_sha256=source.demo._digest(knots),initial_seed_rad=list(source.demo.SEED),
                position_tolerance_m=POS_TOL,orientation_tolerance_rad=ANG_TOL,
                illustrative_speed_cap_rad_s=SPEED,illustrative_acceleration_cap_rad_s2=ACC,
                cases=cases,cases_sha256=source.demo._digest(cases))


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
