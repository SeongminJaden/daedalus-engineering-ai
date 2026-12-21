"""Compare two prescribed access motions from mirrored calibration to the full-pose start."""
import json
import math

import numpy as np
from . import embodiment_behavior_clone_fixed_clearance as clearance

fb, model = clearance.fb, clearance.previous.model
SOURCE = "embodiment-behavior-clone-fixed-clearance-v1.json"
SOURCE_SHA = "cfb0cae088d1e50e66c3b3e966a6a402ad40002c1eef3f00153375b3e85aa2d8"
HZ, DURATION = 96, 2.


def assess(arm, knots, stand_start):
    joints=arm.actuated_joints()
    names=[j.child for j in joints]
    _,(center,axes,half)=clearance.support.prev.boxes(arm,stand_start,names)
    h=clearance.support.LIFT_M/2
    stand=(center-axes[:,1]*(half[1]+h),axes,np.array([half[0],h,half[2]]))
    duration=DURATION/(len(knots)-1)
    intervals=round(duration*HZ)
    delta=model.yaw_delta(arm.link("base_column"),model.source.DENSITY)
    travel=np.abs(np.diff(knots,axis=0))
    lower=np.min(knots,axis=0)-[j.lower_limit for j in joints]
    upper=np.array([j.upper_limit for j in joints])-np.max(knots,axis=0)
    axis=int(np.argmin(np.minimum(lower,upper)))
    worst={}
    failures=[]
    for tick in range(round(DURATION*HZ)+1):
        seg=min(tick//intervals,len(knots)-2)
        q,v,a=fb.dynamics.quintic(knots[seg],knots[seg+1],(tick-seg*intervals)/intervals,duration)
        tau=model.torque(arm,q,v,a,None,delta=delta)
        peak=int(np.argmax(abs(tau)))
        checks=[("torque_nm",10.-abs(tau[peak]),dict(joint=joints[peak].name,signed_nm=float(tau[peak])))]
        for (channel,left,right),(margin,status) in clearance.margins(arm,q,names,stand).items():
            checks.append((channel+"_m",margin,dict(pair=[left,right],status=status)))
        for channel,margin,site in checks:
            site=dict(tick=tick,time_s=tick/HZ,margin=float(margin),**site)
            if channel not in worst or margin<worst[channel]["margin"]:
                worst[channel]=site
            if (channel=="torque_nm" and margin<0) or ("status" in site and site["status"]!="separated"):
                failures.append(dict(channel=channel,**site))
    travel_margin=float(min(lower[axis],upper[axis]))
    return dict(knots_rad=knots.tolist(),segment_duration_s=duration,continuous_travel_margin_rad=travel_margin,
                limiting_travel_joint=joints[axis].name,per_joint_travel_rad=travel.sum(axis=0).tolist(),
                peak_speed_rad_s=float(1.875*travel.max()/duration),
                peak_acceleration_rad_s2=float(10/math.sqrt(3)*travel.max()/duration**2),
                sampled_worst=worst,sampled_failures=failures,passes=travel_margin>=0 and not failures)


def study():
    parent=fb.dynamics.load(SOURCE,SOURCE_SHA)
    pose=fb.dynamics.load(clearance.previous.SOURCE,clearance.previous.SOURCE_SHA)
    cal=fb.dynamics.load(clearance.support.SOURCE,clearance.support.SOURCE_SHA)
    _,_,pair,_,_,arm,key=model.source.matched.inputs()
    mirror=cal["cases"]["mirrored_positive"]
    original=pair["policies"]["learned"]["knots"][0]["q_rad"]
    if (not all(d["plant_sha256"]==key for d in (cal,pose,parent)) or
        parent["pose_source_sha256"]!=clearance.previous.SOURCE_SHA or original!=mirror["start_q_rad"] or
        not pose["passes"] or not pose["pose_knots"][0]["reached"]):
        raise ValueError("Changed installation or access endpoints")
    start,end=mirror["end_q_rad"],pose["pose_knots"][0]["q_rad"]
    routes={name:assess(arm,np.array(waypoints),original) for name,waypoints in (
        ("direct",[start,end]),("via_original",[start,original,end]))}
    return fb.bc.seal(dict(schema="daedalus.bc_fixed_access.v1",source_sha256=SOURCE_SHA,
        pose_sha256=clearance.previous.SOURCE_SHA,calibration_sha256=clearance.support.SOURCE_SHA,
        plant_sha256=key,task_id=pair["task_id"],split="development",duration_s=DURATION,sample_hz=HZ,
        sample_count=round(DURATION*HZ)+1,torque_limit_nm=10.,routes=routes,
        scope="Unloaded aligned rigid plant. Same two-second clock; direct has one rest-to-rest quintic and "
              "via-original has two equal one-second quintics with a full stop. Travel bounds and speed/"
              "acceleration peaks are analytic; no additional speed/acceleration limits registered. Inverse "
              "dynamics and box geometry are sampled at 96 Hz including endpoints. The 50 mm raised stand "
              "is fixed at original installation yaw. Torque and observed gaps apply to these sampled "
              "prescribed postures. Feedback, continuous swept clearance and hardware remain unverified."))


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
