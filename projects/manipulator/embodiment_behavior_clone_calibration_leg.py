"""Track the first retimed calibration leg and test eligibility for a static hold."""
from concurrent.futures import ProcessPoolExecutor
from functools import partial
import json
import numpy as np
from core.assembly import forward_kinematics, position_jacobian
from scipy.spatial.transform import Rotation
from . import embodiment_behavior_clone_pose_pairs as previous

fb, access = previous.fb, previous.thin.access
SOURCE = "embodiment-behavior-clone-pose-pairs-v1.json"
SOURCE_SHA = "49a4c021dbe8c80320eb63ee1869056d083bba9c4c0b13123db73330cdb8bb4c"


def observe(arm, state, target):
    q,v=state
    actual=forward_kinematics(arm,q).tool
    goal=forward_kinematics(arm,target).tool
    return dict(q_rad=q.tolist(),v_rad_s=v.tolist(),actual_base_tool_transform=actual.tolist(),
                position_error_m=float(np.linalg.norm(actual[:3,3]-goal[:3,3])),
                rotation_error_rad=float(Rotation.from_matrix(actual[:3,:3]@goal[:3,:3].T).magnitude()),
                tcp_speed_m_s=float(np.linalg.norm(position_jacobian(arm,q)@v)))


def run(stale):
    source=fb.dynamics.load(SOURCE,SOURCE_SHA)
    control=fb.dynamics.load(previous.thin.SOURCE,source["source_sha256"])
    plan=source["ranked_pairs"][0]
    if plan["ticks"]!=[0,60] or plan["stop_cost"]["segment_ticks"][0]!=82:
        raise ValueError("Changed calibration pair or clock")
    _,_,pair,_,_,controller,_=access.loaded.model.source.matched.inputs()
    plant=access.geometry(controller,control["sections"])
    start,target=[np.array(source["poses"][str(i)]["q_rad"]) for i in plan["ticks"]]
    zero=np.zeros(plant.dof)
    stand=np.array(pair["policies"]["learned"]["knots"][0]["q_rad"])
    delta=access.loaded.model.yaw_delta(plant.link("base_column"),access.loaded.model.source.DENSITY)
    solve=partial(access.loaded.payload.acceleration,delta=delta,payload_kg=.25)
    options=dict(steps=4,controller_payload_kg=.25,controller_arm=controller if stale else plant)
    refs=[fb.dynamics.quintic(start,target,i/82,82/48) for i in range(83)]
    state,leg=access.loaded.simulate(plant,(start,zero),refs,delta,solve,stand,**options)
    arrival=observe(plant,state,target)
    hold=None
    if leg["termination"]=="complete":
        state,hold=access.loaded.simulate(plant,state,[(target,zero,zero)]*73,delta,solve,stand,hold=True,**options)
    last=observe(plant,state,target)
    trial=dict(last_state=access.bracket.snapshot(state),loaded=dict(hold=hold))
    if hold is not None and hold["termination"]=="confirmed":
        trial["loaded"]["release_state"]=trial["last_state"]
    verification=access.tare.access.check_hold(plant,target,trial)
    return dict(controller_sha256=control["sections"]["3" if stale else "2"]["arm_sha256"],
                leg=leg,arrival=arrival,hold=hold,final=last,verification=verification)


def study():
    source=fb.dynamics.load(SOURCE,SOURCE_SHA)
    control=fb.dynamics.load(previous.thin.SOURCE,source["source_sha256"])
    with ProcessPoolExecutor(max_workers=2) as pool:
        rows=dict(zip(("matched","stale"),pool.map(run,(False,True)),strict=True))
    return fb.bc.seal(dict(schema="daedalus.bc_calibration_leg.v1",source_sha256=SOURCE_SHA,
        plant_sha256=control["sections"]["2"]["arm_sha256"],plant_payload_kg=.25,controller_payload_kg=.25,
        controller_hz=48,plant_hz=192,leg_ticks=82,hold_budget_ticks=72,target_q_rad=source["poses"]["60"]["q_rad"],
        cases=rows,scope="Synthetic rigid first leg from rest to a rest-to-rest command, followed by an optional "
        "bounded hold. Eligibility uses 250 ms of sampled TCP position and linear-speed observations. "
        "Rotation, joint velocities and box clearance are diagnostics. No torque reading, payload fit, "
        "second leg or hardware settling certification."))


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
