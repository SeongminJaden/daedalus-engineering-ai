"""Compare full-pose feedback clearances with commands on exactly the observed clock."""
from itertools import combinations
import json
import numpy as np

from . import embodiment_behavior_clone_fixed_pose_replay as previous
from . import embodiment_behavior_clone_pose_support as support

fb = previous.fb
SOURCE = "embodiment-behavior-clone-fixed-pose-replay-v1.json"
SOURCE_SHA = "826b9a2285f09f48a1631d23e71b7c5dccb2d96fca8874e7b9c03065808e3d52"


def margins(arm, q, names, stand):
    stock, pedestal = support.prev.boxes(arm,q,names)
    stock[names[0]]=pedestal
    def separate(a,b):
        sat = support.prev.box_projection_margin(*a,*b)
        return sat["projection_margin_m"]-sat["roundoff_guard_m"], sat["status"]
    values = {}
    for name in names[1:]:
        gap = support.LIFT_M+support.prev.ground_gap(stock[name])
        values["ground","floor",name] = (gap,"separated" if gap>0 else "touch_or_below")
        values["stand","stand",name] = separate(stand,stock[name])
    for i,j in combinations(range(len(names)),2):
        if j>i+1:
            values["nonadjacent",names[i],names[j]]=separate(stock[names[i]],stock[names[j]])
    return values


def compare(arm, stand_start, actual, command, complete):
    if len(actual)>len(command) or (complete and len(actual)!=len(command)):
        raise ValueError("Recorded states disagree with reference clock")
    names=[j.child for j in arm.ordered_joints()]
    _,(c,axes,half)=support.prev.boxes(arm,stand_start,names)
    h=support.LIFT_M/2
    stand=(c-axes[:,1]*(half[1]+h),axes,np.array([half[0],h,half[2]]))
    minima={"observed":{}, "prescribed":{}, "observed_minus_prescribed":{}}
    failed=[]
    for tick,(qa,qc) in enumerate(zip(actual,command)):
        if not np.isfinite([qa,qc]).all():
            raise ValueError("Nonfinite joint state")
        obs,cmd=[margins(arm,q,names,stand) for q in (qa,qc)]
        for key,(value,status) in obs.items():
            channel,a,b=key
            expected,cmd_status=cmd[key]
            for group,margin in (("observed",value),("prescribed",expected),("observed_minus_prescribed",value-expected)):
                prior=minima[group].get(channel)
                if prior is None or margin<prior["margin_m"]:
                    minima[group][channel]=dict(margin_m=float(margin),tick=tick,time_s=tick/fb.HZ,
                        pair=[a,b],observed_margin_m=float(value),prescribed_margin_m=float(expected))
            if status!="separated" or cmd_status!="separated":
                failed.append(dict(tick=tick,pair=[a,b],channel=channel,observed=status,prescribed=cmd_status))
    return dict(sample_count=len(actual),complete=complete,minima=minima,failed=failed,
                observed_sampled_pass=bool(complete and len(actual)>0
                and all(f["observed"]=="separated" for f in failed)))


def study():
    src=fb.dynamics.load(SOURCE,SOURCE_SHA)
    pose=fb.dynamics.load(previous.SOURCE,previous.SOURCE_SHA)
    _,_,pair,_,_,arm,key=previous.model.source.matched.inputs()
    if src["source_sha256"]!=previous.SOURCE_SHA or pose["plant_sha256"]!=key or src["controller_hz"]!=fb.HZ:
        raise ValueError("Changed replay, aligned plant or clock")
    knots=np.array([r["q_rad"] for r in pose["pose_knots"]])
    cmds=[fb.reference(knots,tick)[0] for tick in range(73)]
    start=pair["policies"]["learned"]["knots"][0]["q_rad"]
    rates={}
    for hz in ("192","384"):
        run=src["rates_hz"][hz]["full_pose"]
        states=run["control_tick_q_rad"]
        if states and not np.array_equal(states[0],knots[0]):
            raise ValueError("Changed starting pose")
        rates[hz]=dict(source_checks=run["checks"],source_termination=run["termination"],
                       state_sha256=fb.bc._digest(states),
                       **compare(arm,start,states,cmds,run["checks"]["completed"]))
    return fb.bc.seal(dict(schema="daedalus.bc_fixed_clearance.v1",split="development",source_sha256=SOURCE_SHA,
        pose_source_sha256=previous.SOURCE_SHA,plant_sha256=key,control_hz=fb.HZ,rates=rates,
        scope="Matched 48 Hz controller ticks including start and completed endpoint. 50 mm raised floor-relative "
              "arm with vertical base stock and fixed square stand at the original installation yaw. "
              "Outer boxes, nonadjacent links only. Stand mounting contact excluded. Ground margins use exact "
              "box support; positive guarded SAT margins lower-bound pair separation. Differences compare "
              "signed projection margins for the same pair and tick. Inter-tick clearance, hardware, "
              "cables and approach from the calibration hold remain unassessed."))


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
