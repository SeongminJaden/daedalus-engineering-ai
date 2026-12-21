"""Continue only the timed-out 3 mm destination hold, preserving the qualifying window history."""
from functools import partial
import json

import numpy as np
from core.assembly import gravity_vector, joint_torques
from . import embodiment_behavior_clone_detour_destination as preceding

SOURCE=("embodiment-behavior-clone-detour-destination-v1.json",
        "e762a8c85d747bf388cf51a2f62f4cf5edfdfa29256c6297fb41f5bc09c66c74")
hold=preceding.hold


def study():
    wall=3
    prev=hold.fb.dynamics.load(*SOURCE)
    src=hold.fb.dynamics.load(*preceding.leg.outbound.extension.SOURCE)
    leg=hold.fb.dynamics.load(*preceding.SOURCE)
    if (prev["source_sha256"]!=preceding.SOURCE[1] or
            prev["controller_source_sha256"]!=preceding.leg.outbound.extension.SOURCE[1]):
        raise ValueError("Changed motion or wrist-cap protocol")
    base=hold.fb.dynamics.load(*hold.SOURCE)
    old=prev["cases"][f"{wall}mm"]
    control=base["cases"][f"{wall}mm"]
    if (old["first_end_ticks"]["combined"] is not None or old["failure"] is not None
            or len(old["commands"])!=72 or len(old["poses"])!=73):
        raise ValueError("Missing completed timeout at tick 72")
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
    caps[4]=prev["wrist_pitch_integral_cap_rad_s2"]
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
    for tick in range(72,96):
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
    result=dict(original_status=old["status"],original_end_ticks=old["first_end_ticks"],
                status="released" if eligible else "travel_failed" if failure else "gate_failed" if first["combined"] else "budget_exhausted",
                initial_state=resumed,carried_integral_rad_s2=carried,poses=poses,commands=commands,
                first_end_ticks=first,release_eligible=eligible,release_state=access.bracket.snapshot((q,v)) if eligible else None,
                final_state=access.bracket.snapshot((q,v)),failure=failure,clearance=clearance,
                clipped_updates=clips,integral_cap_updates=sum(bool(np.any(abs(np.array(c["integral_rad_s2"]))==caps)) for c in commands),
                torque_headroom_nm=10.-max(np.max(np.abs(c["requested_nm"])) for c in commands),
                min_joint_travel_margin_rad=travel)

    elapsed=dict(old["elapsed_ticks_by_stage"])
    elapsed["destination_hold"]+=len(commands)
    result.update(first_hold_original_status=old["first_hold_original_status"],
                  elapsed_ticks_by_stage=elapsed,total_detour_ticks=sum(elapsed.values()),
                  elapsed_detour_s=sum(elapsed.values())/fb.HZ)
    thin=prev["cases"]["2mm"]
    if not thin["release_eligible"]:
        raise ValueError("Expected the archived 2 mm release")
    return fb.bc.seal(dict(schema="daedalus.bc_detour_destination_extension.v1",source_sha256=SOURCE[1],
        reference_tick=72,wrist_roll_offset_deg=0,original_deadline=72,additional_budget=24,
        controller_hz=48,plant_hz=192,reused_2mm=dict(release_tick=thin["first_end_ticks"]["combined"],
        release_state=thin["release_state"],elapsed_detour_s=thin["elapsed_detour_s"]),extended_3mm=result,
        scope="Only the timed-out 3 mm hold was continued with its saved joint state, integral, and window "
              "history. Release requires a combined 250 ms sampled motion and command residual window, "
              "travel and clearance checks and unclipped commands. No pose-dependent torque fitting or sensor readings."))


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
