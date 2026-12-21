"""Complete the stopped calibration approach from the first simultaneous hold gate."""
from functools import partial
import json
import numpy as np
from core.assembly import gravity_vector, joint_torques
from . import embodiment_behavior_clone_combined_hold as prior

fb, access, leg = prior.fb, prior.access, prior.leg
SOURCE = "embodiment-behavior-clone-combined-hold-v1.json"
SOURCE_SHA = "04de09c263cc7157bad1032d484e3abf34ee21dd6fe75e8fe3ebab93c576279c"


def study():
    src=fb.dynamics.load(SOURCE,SOURCE_SHA)
    window=fb.dynamics.load(prior.SOURCE,src["source_sha256"])
    signal=fb.dynamics.load(prior.prior.SOURCE,window["source_sha256"])
    first=fb.dynamics.load(prior.prior.previous.SOURCE,signal["source_sha256"])
    plan=fb.dynamics.load(leg.SOURCE,first["source_sha256"])
    direct=fb.dynamics.load(leg.previous.thin.SOURCE,plan["source_sha256"])
    _,_,design,_,_,original,_=access.loaded.model.source.matched.inputs()
    arm=access.geometry(original,direct["sections"])
    key=direct["sections"]["2"]["arm_sha256"]
    outcome=src["cases"]["matched"]
    tick=outcome["first_end_ticks"]["combined"]
    start_tick=outcome["original_stop_tick"]
    if (first["plant_sha256"]!=key or tick!=30 or start_tick!=22 or src["cases"]["stale"]["first_end_ticks"]["combined"] is not None
        or plan["ranked_pairs"][0]["stop_cost"]["segment_ticks"]!=[82,51]):
        raise ValueError("Changed branch, timing or design")
    target,end=np.array(first["target_q_rad"]),np.array(direct["goal_q_rad"])
    state=tuple(np.array(first["cases"]["matched"]["final"][k]) for k in ("q_rad","v_rad_s"))
    stand=np.array(design["policies"]["learned"]["knots"][0]["q_rad"])
    zero=np.zeros(arm.dof)
    density=access.loaded.model.source.DENSITY
    delta=access.loaded.model.yaw_delta(arm.link("base_column"),density)
    solve=partial(access.loaded.payload.acceleration,delta=delta,payload_kg=.25)
    options=dict(steps=4,controller_payload_kg=.25)
    calls=0
    def verify_step(plant,q,v,applied,rho):
        nonlocal calls
        if calls%8==0:
            static=joint_torques(plant,q,rho,tip_force_n=.25*gravity_vector())
            archived=outcome["commands"][start_tick+calls//8]["channel_residual_nm"]
            if (applied-static)[1:3].tolist()!=archived:
                raise ValueError("Reconstructed hold command mismatch")
        calls+=1
        return solve(plant,q,v,applied,rho)
    state,extra=access.loaded.simulate(arm,state,[(target,zero,zero)]*(tick-start_tick+1),delta,verify_step,stand,**options)
    release=leg.observe(arm,state,target)
    boundary=outcome["poses"][tick]
    if calls!=8*(tick-start_tick) or any(release[k]!=boundary[k] for k in ("position_error_m","tcp_speed_m_s")):
        raise ValueError("Changed tick-30 boundary")
    refs=[fb.dynamics.quintic(target,end,i/51,51/48) for i in range(52)]
    state,motion=access.loaded.simulate(arm,state,refs,delta,solve,stand,**options)
    arrival=leg.observe(arm,state,end)
    hold=None
    if motion["termination"]=="complete":
        state,hold=access.loaded.simulate(arm,state,[(end,zero,zero)]*73,delta,solve,stand,hold=True,**options)
    trial=dict(last_state=access.bracket.snapshot(state),loaded=dict(hold=hold))
    if hold is not None and hold["termination"]=="confirmed":
        trial["loaded"]["release_state"]=trial["last_state"]
    check=access.tare.access.check_hold(arm,end,trial)
    elapsed=(82+tick+51+check["first_confirmed_tick"])/48 if check["eligible"] else None
    direct_time=(96+direct["thin"]["verification"]["first_confirmed_tick"])/48
    return fb.bc.seal(dict(schema="daedalus.bc_calibration_second.v1",source_sha256=SOURCE_SHA,
        direct_sha256=plan["source_sha256"],plant_sha256=key,controller_hz=48,plant_hz=192,
        stale_status="unreached",stale_stop_tick=src["cases"]["stale"]["original_stop_tick"],
        handoff=release,hold_extension=extra,second_leg=motion,arrival=arrival,final_hold=hold,
        last_state=trial["last_state"],final_verification=check,elapsed_to_final_release_s=elapsed,
        direct_elapsed_to_final_release_s=direct_time,extra_elapsed_s=None if elapsed is None else elapsed-direct_time,
        scope="Matched 2 mm controller and plant carry the combined tick-30 state into the retimed second "
              "leg. Final release uses the same kinematic dwell as the direct path. Elapsed time runs from "
              "initial approach to final release, excluding acquisition and downstream task. Synthetic rigid "
              "simulation. Clearance sampled at controller ticks. No sensor reading."))


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
