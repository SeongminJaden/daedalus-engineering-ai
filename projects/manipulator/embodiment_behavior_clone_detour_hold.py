"""Resume bounded integral feedback at the five-degree detour target."""
from concurrent.futures import ProcessPoolExecutor
from functools import partial
import json

import numpy as np
from core.assembly import gravity_vector, joint_torques
from . import embodiment_behavior_clone_detour_motion as leg

SOURCE=("embodiment-behavior-clone-detour-motion-v1.json",
        "90e18da0800c82c589a0a123c7a04f82f6c3b434f95375b52c1ac9f0f06bea11")
hold=leg.hold


def run(wall, *, integral_gain=None, damping=hold.fb.KD, arrival=None, plant_payload_kg=.25, controller_payload_kg=.25, steps=4, proportional=hold.fb.KP):
    if not np.isfinite(proportional) or proportional<0:
        raise ValueError("Invalid proportional gain")
    if steps not in (4,8):
        raise ValueError("Expected four or eight midpoint substeps per command")
    if not np.isfinite(controller_payload_kg) or controller_payload_kg<0:
        raise ValueError("Invalid controller payload")
    if not np.isfinite(plant_payload_kg) or plant_payload_kg<0:
        raise ValueError("Invalid plant payload")
    if not np.isfinite(damping) or damping < 0:
        raise ValueError("Expected finite nonnegative damping")
    parent=hold.fb.dynamics.load(*SOURCE)
    src=hold.fb.dynamics.load(*leg.extension.SOURCE)
    gain=src["ki_s3"] if integral_gain is None else integral_gain
    if not np.isfinite(gain) or gain<0:
        raise ValueError("Expected finite nonnegative integral gain")
    old=parent["cases"][f"{wall}mm"] if arrival is None else arrival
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
    solve=partial(access.loaded.payload.acceleration,delta=delta,payload_kg=plant_payload_kg)
    joints=plant.actuated_joints()
    lo=np.array([j.lower_limit for j in joints])
    hi=np.array([j.upper_limit for j in joints])
    travel=float(np.min(np.minimum(q-lo,hi-q)))
    poses,commands=[dict(tick=0,**old["arrival"])],[]
    first=dict(kinematic=None,command=None,combined=None)
    failure=None
    for tick in range(72):
        feedback=np.clip(feedback+gain*(target-q)/fb.HZ,-caps,caps)
        request=access.loaded.payload.torque(ctrl,q,v,proportional*(target-q)-damping*v+feedback,
                                             None,delta=delta,payload_kg=controller_payload_kg)
        applied=np.clip(request,-10.,10.)
        static=joint_torques(plant,q,density,tip_force_n=plant_payload_kg*gravity_vector())
        commands.append(dict(tick=tick,integral_rad_s2=feedback.tolist(),requested_nm=request.tolist(),
                             applied_nm=applied.tolist(),channel_residual_nm=(applied-static)[1:3].tolist()))
        for sub in range(steps):
            q,v=fb.midpoint_step(plant,q,v,applied,1/(steps*fb.HZ),plant_acceleration=solve)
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
    states=[np.array(p["q_rad"]) for p in poses]
    stand=np.array(design["policies"]["learned"]["knots"][0]["q_rad"])
    clearance=access.loaded.settle.replay.clearance.compare(plant,stand,states,[target]*len(states),failure is None)
    clips=sum(c["requested_nm"]!=c["applied_nm"] for c in commands)
    eligible=(first["combined"] is not None and not failure and clips==0 and old["motion"]["clipped_updates"]==0
              and old["motion"]["clearance"]["observed_sampled_pass"] and clearance["observed_sampled_pass"])
    return dict(status="released" if eligible else "travel_failed" if failure else "gate_failed" if first["combined"] is not None else "budget_exhausted",
                final_integral_rad_s2=feedback.tolist(),
                initial_state=resumed,carried_integral_rad_s2=carried,poses=poses,commands=commands,
                first_end_ticks=first,release_eligible=eligible,release_state=access.bracket.snapshot((q,v)) if eligible else None,
                final_state=access.bracket.snapshot((q,v)),failure=failure,clearance=clearance,
                clipped_updates=clips,integral_cap_updates=sum(bool(np.any(abs(np.array(c["integral_rad_s2"]))==caps)) for c in commands),
                torque_headroom_nm=10.-max(np.max(np.abs(c["requested_nm"])) for c in commands),
                min_joint_travel_margin_rad=travel)


def study():
    with ProcessPoolExecutor(max_workers=2) as pool:
        cases=dict(zip(("2mm","3mm"),pool.map(run,(2,3)),strict=True))
    return hold.fb.bc.seal(dict(schema="daedalus.bc_detour_hold.v1",wrist_roll_offset_deg=5,wrist_pitch_integral_cap_rad_s2=5.3,source_sha256=SOURCE[1],
        controller_source_sha256=leg.extension.SOURCE[1],reference_tick=72,hold_budget_ticks=72,
        window_ticks=12,controller_hz=48,plant_hz=192,cases=cases,
        scope="Carry both actual joint states and the moving leg's frozen integral. Resume integral accumulation "
              "at the first hold command. A fresh 250 ms window requires all 13 bounding motion samples and 12 "
              "shoulder/elbow residuals. Residuals are pose-matched applied commands minus modeled gravity. "
              "Clearance sampled at control ticks. Known 250 g TCP point load. No physical sensor data."))


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
