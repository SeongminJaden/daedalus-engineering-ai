"""Continue the tick-72 wrist-cap holds through their first combined dwell."""
from concurrent.futures import ProcessPoolExecutor
from functools import partial
import json

import numpy as np
from core.assembly import gravity_vector, joint_torques
from . import embodiment_behavior_clone_second_cap as preceding

SOURCE=("embodiment-behavior-clone-second-cap-v1.json",
        "85d46bf01d19a78aa8d47330eaa91d470ade842817679f629217000b41791b55")
hold=preceding.hold


def run(wall):
    prev=hold.fb.dynamics.load(*SOURCE)
    src=hold.fb.dynamics.load(*preceding.leg.extension.SOURCE)
    leg=hold.fb.dynamics.load(*preceding.SOURCE)
    if (prev["source_sha256"]!=preceding.SOURCE[1] or
            prev["controller_source_sha256"]!=preceding.leg.extension.SOURCE[1]):
        raise ValueError("Changed motion or wrist-cap protocol")
    base=hold.fb.dynamics.load(*hold.SOURCE)
    old=prev["cases"][f"{wall}mm"]
    control=base["cases"][f"{wall}mm"]
    if (old["first_end_ticks"]["combined"] is not None or old["failure"] is not None
            or len(old["commands"])!=120 or len(old["poses"])!=121):
        raise ValueError("Missing completed timeout at tick 120")
    access,fb=hold.access,hold.fb
    _,_,design,_,_,original,_=access.loaded.model.source.matched.inputs()
    ctrl,plant=[access.tare.beam.section_arm(original,(50,70,w)) for w in (2.5,wall)]
    for arm,key in ((ctrl,"controller_sha256"),(plant,"plant_sha256")):
        if fb.bc._digest(arm.model_dump(mode="json"))!=control[key]:
            raise ValueError("Changed arm")
    q,v=[np.array(old["final_state"][key]) for key in ("q_rad","v_rad_s")]
    resumed=access.bracket.snapshot((q,v))
    if any(resumed[key]!=old["poses"][-1][key] for key in resumed):
        raise ValueError("Archived release boundary mismatch")
    feedback=np.array(old["commands"][-1]["integral_rad_s2"])
    carried=feedback.tolist()
    caps=np.array(src["caps_rad_s2"])
    caps[4]=prev["wrist_cap_rad_s2"]
    target=np.array(leg["target_q_rad"])
    density=access.loaded.model.source.DENSITY
    delta=access.loaded.model.yaw_delta(ctrl.link("base_column"),density)
    solve=partial(access.loaded.payload.acceleration,delta=delta,payload_kg=src["payload_kg"])
    joints=plant.actuated_joints()
    lo=np.array([j.lower_limit for j in joints])
    hi=np.array([j.upper_limit for j in joints])
    travel=float(np.min(np.minimum(q-lo,hi-q)))
    poses,commands=[],[]
    first=old["first_end_ticks"]
    failure=None
    for tick in range(120,168):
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
        first=hold.combined.windows(old["poses"]+poses,old["commands"]+commands,src["command_residual_limit_nm"])
        if first["combined"] is not None:
            break
    states=[np.array(old["final_state"]["q_rad"])]+[np.array(p["q_rad"]) for p in poses]
    stand=np.array(design["policies"]["learned"]["knots"][0]["q_rad"])
    clearance=access.loaded.settle.replay.clearance.compare(plant,stand,states,[target]*len(states),failure is None)
    clips=sum(c["requested_nm"]!=c["applied_nm"] for c in commands)
    eligible=(first["combined"] is not None and not failure and clips==0 and old["clipped_updates"]==0
              and old["clearance"]["observed_sampled_pass"] and clearance["observed_sampled_pass"])
    parts=dict(first_leg=base["leg_ticks"],first_hold=leg["cases"][f"{wall}mm"]["release_tick"],
               second_leg=leg["leg_updates"],second_hold=120+len(poses))
    cycle_s=sum(parts.values())/fb.HZ
    if failure:
        cycle_s+=failure["substep"]/192
    return dict(deadlines={"72":old["deadline_end_ticks"],"120":old["first_end_ticks"]},
                status="released" if eligible else "travel_failed" if failure else "gate_failed" if first["combined"] else "budget_exhausted",
                cycle_completed_updates=parts,cycle_elapsed_s=cycle_s,
                initial_state=resumed,carried_integral_rad_s2=carried,poses=poses,commands=commands,
                first_end_ticks=first,release_eligible=eligible,release_state=access.bracket.snapshot((q,v)) if eligible else None,
                final_state=access.bracket.snapshot((q,v)),failure=failure,clearance=clearance,
                clipped_updates=clips,integral_cap_updates=sum(bool(np.any(abs(np.array(c["integral_rad_s2"]))==caps)) for c in commands),
                torque_headroom_nm=10.-max(np.max(np.abs(c["requested_nm"])) for c in commands),
                min_joint_travel_margin_rad=travel)


def study():
    with ProcessPoolExecutor(max_workers=2) as pool:
        cases=dict(zip(("2mm","3mm"),pool.map(run,(2,3)),strict=True))
    return hold.fb.bc.seal(dict(schema="daedalus.bc_second_extension.v1",source_sha256=SOURCE[1],
        reference_tick=72,previous_deadlines=[72,120],additional_budget=48,controller_hz=48,plant_hz=192,
        cycle_seconds_2mm_minus_3mm=cases["2mm"]["cycle_elapsed_s"]-cases["3mm"]["cycle_elapsed_s"],
        cases=cases,scope="Carry state, integral and window history; stop at first combined 250 ms motion and "
        "command residual window. Release also requires simulated travel, sampled geometric clearance and "
        "unclipped torque. The original deadlines remain failures. Cycle time starts at the first approach and excludes acquisition, processing and switching latency. No hardware release."))


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
