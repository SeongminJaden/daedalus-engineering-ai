"""Evaluate a shared 5.3 rad/s² wrist cap and a bounded second-stop extension."""
from concurrent.futures import ProcessPoolExecutor
from functools import partial
import json

import numpy as np
from core.assembly import gravity_vector, joint_torques
from . import embodiment_behavior_clone_ranked_leg as leg

SOURCE=("embodiment-behavior-clone-ranked-leg-v1.json",
        "01b33cb9a4b2521c3ee1f3975fd8b7174d4b70146fecfd5317201fcd17c675f5")
hold=leg.hold
CONTROL=("embodiment-behavior-clone-ranked-second-hold-v1.json",
         "fc57da5861da43d033384a8f107c4a105a33e9da490cf55beebd39105e4bbb69")
DIAG=("embodiment-behavior-clone-second-compensation-v1.json",
      "8301cf4df1c7df857fcdb2f048d5f83aa7598cfa5fd77de87fd0bb4b61b567b3")


def run(wall):
    parent=hold.fb.dynamics.load(*SOURCE)
    src=hold.fb.dynamics.load(*leg.extension.SOURCE)
    old=parent["cases"][f"{wall}mm"]
    control=hold.fb.dynamics.load(*hold.SOURCE)["cases"][f"{wall}mm"]
    if old["status"]!="complete":
        return dict(status="unreached", release_eligible=False,release_state=None)
    access,fb=hold.access,hold.fb
    _,_,design,_,_,original,_=access.loaded.model.source.matched.inputs()
    ctrl,plant=[access.tare.beam.section_arm(original,(50,70,w)) for w in (2.5,wall)]
    for arm,key in ((ctrl,"controller_sha256"),(plant,"plant_sha256")):
        if fb.bc._digest(arm.model_dump(mode="json"))!=control[key]:
            raise ValueError("Changed arm")
    q,v=[np.array(old["arrival"][key]) for key in ("q_rad","v_rad_s")]
    resumed=access.bracket.snapshot((q,v))
    if resumed["q_rad"]!=old["motion"]["control_tick_q_rad"][-1]:
        raise ValueError("Archived release boundary mismatch")
    feedback=np.array(old["frozen_integral_rad_s2"])
    carried=feedback.tolist()
    caps=np.array(src["caps_rad_s2"])
    caps[4]=5.3
    target=np.array(parent["target_q_rad"])
    density=access.loaded.model.source.DENSITY
    delta=access.loaded.model.yaw_delta(ctrl.link("base_column"),density)
    solve=partial(access.loaded.payload.acceleration,delta=delta,payload_kg=src["payload_kg"])
    joints=plant.actuated_joints()
    lo=np.array([j.lower_limit for j in joints])
    hi=np.array([j.upper_limit for j in joints])
    travel=float(np.min(np.minimum(q-lo,hi-q)))
    poses,commands=[dict(tick=0,**old["arrival"])],[]
    first=dict(kinematic=None,command=None,combined=None)
    failure=None
    previous=fb.dynamics.load(*CONTROL)["cases"][f"{wall}mm"]
    if previous["initial_state"]!=resumed or previous["carried_integral_rad_s2"]!=carried or previous["status"]!="budget_exhausted":
        raise ValueError("Prior hold mismatch")
    if wall==3:
        for p,c in zip(previous["poses"][:-1],previous["commands"],strict=True):
            feedback=np.clip(feedback+src["ki_s3"]*(target-p["q_rad"])/fb.HZ,-caps,caps)
            if feedback.tolist()!=c["integral_rad_s2"]:
                raise ValueError("Cannot reuse changed integral command")
        poses=previous["poses"].copy()
        commands=previous["commands"].copy()
        first=previous["first_end_ticks"]
        q,v=(np.array(previous["final_state"][k]) for k in ("q_rad","v_rad_s"))
        travel=previous["min_joint_travel_margin_rad"]
        if len(commands)!=72 or feedback.tolist()!=previous["final_integral_rad_s2"]:
            raise ValueError("Incomplete archived prefix")
    for tick in range(len(commands),120):
        feedback=np.clip(feedback+src["ki_s3"]*(target-q)/fb.HZ,-caps,caps)
        request=access.loaded.payload.torque(ctrl,q,v,fb.KP*(target-q)-fb.KD*v+feedback,
                                             None,delta=delta,payload_kg=src["payload_kg"])
        applied=np.clip(request,-10.,10.)
        static=joint_torques(plant,q,density,tip_force_n=src["payload_kg"]*gravity_vector())
        commands.append(dict(tick=tick,integral_rad_s2=feedback.tolist(),requested_nm=request.tolist(),
                             applied_nm=applied.tolist(),channel_residual_nm=(applied-static)[1:3].tolist()))
        for sub in range(4):
            q,v=fb.midpoint_step(plant,q,v,applied,1/192,plant_acceleration=solve)
            if not np.isfinite([q,v]).all():
                raise ValueError("Nonfinite continuation state")
            travel=min(travel,float(np.min(np.minimum(q-lo,hi-q))))
            if travel<0:
                failure=dict(tick=tick,substep=sub+1)
                break
        if failure:
            break
        poses.append(dict(tick=tick+1,**hold.stop.mid.leg.observe(plant,(q,v),target)))
        first=hold.combined.windows(poses,commands,src["command_residual_limit_nm"])
        if first["combined"] is not None:
            break
    deadline=min(72,len(poses)-1)
    deadline_windows=hold.combined.windows(poses[:deadline+1],commands[:deadline],src["command_residual_limit_nm"])
    deadline_state=poses[deadline]
    states=[np.array(p["q_rad"]) for p in poses]
    stand=np.array(design["policies"]["learned"]["knots"][0]["q_rad"])
    clearance=access.loaded.settle.replay.clearance.compare(plant,stand,states,[target]*len(states),failure is None)
    clips=sum(c["requested_nm"]!=c["applied_nm"] for c in commands)
    eligible=(first["combined"] is not None and not failure and clips==0 and old["motion"]["clipped_updates"]==0
              and old["motion"]["clearance"]["observed_sampled_pass"] and clearance["observed_sampled_pass"])
    return dict(status="released" if eligible else "travel_failed" if failure else "gate_failed" if first["combined"] is not None else "budget_exhausted",
                final_integral_rad_s2=feedback.tolist(),deadline_tick=deadline,
                deadline_state=deadline_state,deadline_end_ticks=deadline_windows,baseline_status=previous["status"],
                reused_prefix_commands=72 if wall==3 else 0,
                initial_state=resumed,carried_integral_rad_s2=carried,poses=poses,commands=commands,
                first_end_ticks=first,release_eligible=eligible,release_state=access.bracket.snapshot((q,v)) if eligible else None,
                final_state=access.bracket.snapshot((q,v)),failure=failure,clearance=clearance,
                clipped_updates=clips,integral_cap_updates=sum(bool(np.any(abs(np.array(c["integral_rad_s2"]))==caps)) for c in commands),
                torque_headroom_nm=10.-max(np.max(np.abs(c["requested_nm"])) for c in commands),
                min_joint_travel_margin_rad=travel)


def study():
    diag=hold.fb.dynamics.load(*DIAG)
    if diag["hold_archive_sha256"]!=CONTROL[1]:
        raise ValueError("Changed diagnosis")
    with ProcessPoolExecutor(max_workers=2) as pool:
        cases=dict(zip(("2mm","3mm"),pool.map(run,(2,3)),strict=True))
    return hold.fb.bc.seal(dict(schema="daedalus.bc_second_cap.v1",baseline_sha256=CONTROL[1],diagnosis_sha256=DIAG[1],wrist_cap_rad_s2=5.3,extension_budget_ticks=48,source_sha256=SOURCE[1],
        controller_source_sha256=leg.extension.SOURCE[1],reference_tick=72,hold_budget_ticks=72,
        window_ticks=12,controller_hz=48,plant_hz=192,cases=cases,
        scope="Carry both actual joint states and the moving leg's frozen integral. Resume integral accumulation "
              "at the first hold command. A fresh 250 ms window requires all 13 bounding motion samples and 12 "
              "shoulder/elbow residuals. Residuals are pose-matched applied commands minus modeled gravity. "
              "Clearance sampled at control ticks. Known 250 g TCP point load. No physical sensor data."))


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
