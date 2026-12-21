"""Bounded fourth-stop detours from reference tick 72 for four fixed load witnesses."""
import json
import math
import numpy as np
from core.assembly import gravity_vector,joint_torques
from . import embodiment_behavior_clone_extra_pose as previous
from . import embodiment_behavior_clone_fixed_clearance as clearance

SOURCE=("embodiment-behavior-clone-extra-pose-v1.json",
        "9bb93dd2715a4be7a049493314c7f709b703334b33601058b92f182357136155")
OFFSETS=(-30,-15,-5,5,15,30)
SEGMENTS=12


def motion_ticks(angle_deg):
    distance=math.radians(abs(angle_deg))
    return 2*math.ceil(48*max(1.875*distance,math.sqrt(10/math.sqrt(3)*distance/2)))


def study():
    env=previous.box.shared.uncertainty.angles.PAIR.envelope
    load=env.fb.dynamics.load
    old=load(*SOURCE)
    cfg=load(*previous.SOURCE)
    source=previous.box.shared.uncertainty.angles.PAIR.SOURCES["poses"]
    if old["matched_source_sha256"]!=previous.SOURCE[1] or old["pose_source_sha256"]!=source[1]:
        raise ValueError("Changed witness or route source")
    start=np.array(load(*source)["poses"]["72"]["q_rad"])
    _,_,design,_,_,original,_=env.access.loaded.model.source.matched.inputs()
    arms=[env.access.tare.beam.section_arm(original,(50,70,w)) for w in (2,3)]
    joints=original.actuated_joints()
    names=[j.child for j in original.ordered_joints()]
    # Both empty rectangular beam envelopes have identical outer dimensions.
    for name in names:
        a,b=[arm.link(name) for arm in arms]
        if (a.length_m,a.genome.section.outer_height_m,a.genome.section.outer_width_m)!=(
                b.length_m,b.genome.section.outer_height_m,b.genome.section.outer_width_m):
            raise ValueError("Different outer geometry")
    stand_q=np.array(design["policies"]["learned"]["knots"][0]["q_rad"])
    _,(c,axes,half)=clearance.support.prev.boxes(arms[0],stand_q,names)
    h=clearance.support.LIFT_M/2
    stand=(c-axes[:,1]*(half[1]+h),axes,np.array([half[0],h,half[2]]))
    rho=env.access.loaded.model.source.DENSITY
    cases=[]
    for axis in (2,3,4):
        for degrees in OFFSETS:
            q=start.copy()
            q[axis]+=math.radians(degrees)
            travel=min(min(min(x,y)-j.lower_limit,j.upper_limit-max(x,y))
                       for x,y,j in zip(start,q,joints,strict=True))
            gaps={}
            torque_margin=math.inf
            for step,pose in enumerate(np.linspace(start,q,SEGMENTS+1)):
                for key,(value,status) in clearance.margins(arms[0],pose,names,stand).items():
                    channel,*pair=key
                    if channel not in gaps or value<gaps[channel]["margin_m"]:
                        gaps[channel]=dict(margin_m=float(value),sample=step,pair=pair,status=status)
                for w,arm in zip((2,3),arms):
                    tau=joint_torques(arm,pose,rho,tip_force_n=.25*gravity_vector())
                    idx=int(np.argmax(abs(tau)))
                    margin=10-abs(tau[idx])
                    if margin<torque_margin:
                        torque_margin=margin
                        torque_site=dict(sample=step,wall_mm=w,joint=joints[idx].name,torque_nm=tau[idx])
            physical=bool(travel>=0 and torque_margin>=0 and all(x["status"]=="separated" for x in gaps.values()))
            cells={}
            if physical:
                for name,r in cfg["cases"].items():
                    for mode in ("fixed","pose_dependent"):
                        cells[name+"_"+mode]=previous.evaluate(arms,rho,["j2_shoulder","j3_elbow"],q,
                                                    r[mode],mode,old["threshold_nm"])
            active=[v["lower_nm"] for v in cells.values() if v["lower_nm"] is not None]
            cases.append(dict(joint=joints[axis].name,offset_deg=degrees,target_q_rad=q.tolist(),travel_rad=travel,
                sampled_clearance=gaps,static_headroom_nm=torque_margin,static_torque_witness=torque_site,
                feasible=physical,added_motion_ticks=motion_ticks(degrees),added_motion_s=motion_ticks(degrees)/48,
                witness_results=cells,worst_margin_nm=min(active)-old["threshold_nm"] if active else None,
                rejects_all=physical and all(v["status"] in ("rejected","excluded_joint_travel") for v in cells.values())))
    cases.sort(key=lambda r:(not r["feasible"],-(r["worst_margin_nm"] if r["worst_margin_nm"] is not None else -math.inf),
                             r["added_motion_ticks"]))
    for c in cases:
        c["pareto"]=c["feasible"] and not any(o["feasible"] and o["worst_margin_nm"]>=c["worst_margin_nm"]
             and o["added_motion_ticks"]<=c["added_motion_ticks"] and
             (o["worst_margin_nm"]>c["worst_margin_nm"] or o["added_motion_ticks"]<c["added_motion_ticks"]) for o in cases)
    return env.fb.bc.seal(dict(schema="daedalus.bc_offroute.v1",prior_screen_sha256=SOURCE[1],
        pose_source_sha256=source[1],witness_source_sha256=previous.SOURCE[1],reference_tick=72,
        start_q_rad=start.tolist(),samples_per_leg=SEGMENTS+1,overlap_threshold_nm=old["threshold_nm"],cases=cases,
        scope="Single-joint detours in elbow, wrist roll or wrist pitch. Outbound and return retrace the same "
              "joint line. Motion cost assumes illustrative 1 rad/s and 2 rad/s² rest-to-rest quintic limits; "
              "round each leg up to 48 Hz ticks. No dwell or acquisition time. Static gravity torque at 250 g "
              "TCP and clearance use 13 geometric samples along the nominal path, with no tracking or braking "
              "simulation. Travel extrema occur at endpoints. Torque separation is conditional on the four "
              "archived competing loads and their respective angle-error models; all-load identification remains open."))


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
