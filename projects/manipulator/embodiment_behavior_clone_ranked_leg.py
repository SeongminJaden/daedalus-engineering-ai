"""Second ranked calibration leg with an unchanged midpoint controller and frozen integral."""
from concurrent.futures import ProcessPoolExecutor
from functools import partial
import json

import numpy as np

from . import embodiment_behavior_clone_wrist_extension as extension

hold=extension.hold
stop=hold.stop
SOURCE=("embodiment-behavior-clone-wrist-extension-v1.json",
        "d6f9be5ab959056381ea45079dc558f6b39c24748807570bcfa4c3d92c0b9c6b")


def protocol():
    pose_data=hold.fb.dynamics.load(*stop.pair.SOURCES["poses"])
    ticks,_,_=stop.protocol()
    start,target=(np.array(pose_data["poses"][str(t)]["q_rad"]) for t in ticks[1:])
    return start,target,stop.planning.stop_cost(ticks)["segment_ticks"][1]


def run(wall):
    fb,access=hold.fb,hold.access
    archive=fb.dynamics.load(*SOURCE)
    control=fb.dynamics.load(*hold.SOURCE)["cases"][f"{wall}mm"]
    row=archive["cases"][f"{wall}mm"]
    if not row["release_eligible"]:
        return dict(status="unreached",release_tick=None)
    start,target,n=protocol()
    q,v=(np.array(row["release_state"][k]) for k in ("q_rad","v_rad_s"))
    if row["release_state"]!=row["final_state"] or row["first_end_ticks"]["combined"]!=row["poses"][-1]["tick"]:
        raise ValueError("Unverified release boundary")
    feedback=np.array(row["commands"][-1]["integral_rad_s2"])
    last=np.array(row["commands"][-1]["applied_nm"])
    _,_,design,_,_,original,_=access.loaded.model.source.matched.inputs()
    plant,ctrl=[access.tare.beam.section_arm(original,(50,70,w)) for w in (wall,2.5)]
    for arm,key in ((plant,"plant_sha256"),(ctrl,"controller_sha256")):
        if fb.bc._digest(arm.model_dump(mode="json"))!=control[key]:
            raise ValueError("Changed plant or controller")
    delta=access.loaded.model.yaw_delta(plant.link("base_column"),access.loaded.model.source.DENSITY)
    solve=partial(access.loaded.payload.acceleration,delta=delta,payload_kg=.25)
    expected=access.loaded.payload.torque(ctrl,q,v,fb.KP*(start-q)-fb.KD*v+feedback,None,delta=delta,payload_kg=.25)
    first=[]
    def observe(arm,pos,velocity,tau,density):
        if not first:
            first.extend(tau.tolist())
        return solve(arm,pos,velocity,tau,density)
    refs=[]
    for i in range(n+1):
        goal,speed,acceleration=fb.dynamics.quintic(start,target,i/n,n/fb.HZ)
        refs.append((goal,speed,acceleration+feedback))
    stand=np.array(design["policies"]["learned"]["knots"][0]["q_rad"])
    state,motion=access.loaded.simulate(plant,(q,v),refs,delta,observe,stand,steps=4,controller_payload_kg=.25,
                                        controller_arm=ctrl,record_poses=True)
    if not np.allclose(first,np.clip(expected,-10,10),rtol=0,atol=1e-13):
        raise ValueError("Changed integral contribution at handoff")
    return dict(status=motion["termination"],release_tick=row["first_end_ticks"]["combined"],
                initial_state=row["release_state"],frozen_integral_rad_s2=feedback.tolist(),
                last_hold_applied_nm=last.tolist(),first_motion_applied_nm=first,
                max_handoff_torque_change_nm=float(max(abs(first-last))),motion=motion,
                peak_tracking_error_m=max(s["position_norm_m"] for s in motion["trace"]),
                arrival=stop.mid.leg.observe(plant,state,target))


def study():
    start,target,n=protocol()
    with ProcessPoolExecutor(max_workers=2) as pool:
        cases=dict(zip(("2mm","3mm"),pool.map(run,(2,3)),strict=True))
    return hold.fb.bc.seal(dict(schema="daedalus.bc_ranked_leg.v1",source_sha256=SOURCE[1],
        pose_source_sha256=stop.pair.SOURCES["poses"][1],reference_ticks=[36,72],leg_updates=n,
        leg_duration_s=n/48,controller_hz=48,plant_hz=192,payload_kg=.25,controller_wall_mm=2.5,
        start_q_rad=start.tolist(),target_q_rad=target.tolist(),cases=cases,
        scope="Carry actual joint position and velocity. Freeze the last issued integral acceleration "
              "throughout the moving quintic, with no integration, reset, plant-label input or geometry switch. "
              "The bias changes controller torque only. Reference positions and velocities follow the archived route. "
              "Travel is checked at substeps and outer-box clearance at control ticks. No destination hold, "
              "static sensor acquisition, uncertain payload or contact dynamics."))


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
