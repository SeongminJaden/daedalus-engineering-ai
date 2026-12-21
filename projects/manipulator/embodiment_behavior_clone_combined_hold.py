"""Find simultaneous kinematic and actuator-command dwell over a fixed 72-update hold."""
from concurrent.futures import ProcessPoolExecutor
from functools import partial
import json
import numpy as np
from core.assembly import gravity_vector, joint_torques
from . import embodiment_behavior_clone_hold_window as prior

fb, access, leg = prior.fb, prior.access, prior.previous.leg
SOURCE = "embodiment-behavior-clone-hold-window-v1.json"
SOURCE_SHA = "1cdc37a1a691876c86f3665a368f689d765f7dc884551ae0d1ceee5b8af129a8"


def windows(poses,commands,reference):
    if len(poses)!=len(commands)+1:
        raise ValueError("Each issued command requires two bounding poses")
    first=dict(kinematic=None,command=None,combined=None)
    for end in range(12,len(poses)):
        p=poses[end-12:end+1]
        c=commands[end-12:end]
        motion=all(r["position_error_m"]<=.0005 and r["tcp_speed_m_s"]<=.001 for r in p)
        torque=all(np.max(np.abs(r["channel_residual_nm"]))<=reference for r in c)
        for key,passes in (("kinematic",motion),("command",torque),("combined",motion and torque)):
            if passes and first[key] is None:
                first[key]=end
    return first


def run(mode):
    parent=fb.dynamics.load(SOURCE,SOURCE_SHA)
    signal=fb.dynamics.load(prior.SOURCE,parent["source_sha256"])
    src=fb.dynamics.load(prior.previous.SOURCE,signal["source_sha256"])
    pair=fb.dynamics.load(leg.SOURCE,src["source_sha256"])
    catalog=fb.dynamics.load(leg.previous.thin.SOURCE,pair["source_sha256"])
    original=access.loaded.model.source.matched.inputs()[-2]
    plant=access.geometry(original,catalog["sections"])
    ctrl=plant if mode=="matched" else original
    axes=[next(i for i,j in enumerate(plant.actuated_joints()) if j.name==name) for name in signal["channels"]]
    archive=src["cases"][mode]
    old=parent["cases"][mode]
    old_tick=old["end_tick_exclusive"]
    q,v=(np.array(archive["arrival"][k]) for k in ("q_rad","v_rad_s"))
    target=np.array(src["target_q_rad"])
    density=access.loaded.model.source.DENSITY
    delta=access.loaded.model.yaw_delta(plant.link("base_column"),density)
    solve=partial(access.loaded.payload.acceleration,delta=delta,payload_kg=.25)
    poses,commands=[],[]
    for tick in range(73):
        observation=leg.observe(plant,(q,v),target)
        poses.append(dict(tick=tick,position_error_m=observation["position_error_m"],tcp_speed_m_s=observation["tcp_speed_m_s"]))
        if tick==old_tick and (q.tolist()!=archive["final"]["q_rad"] or v.tolist()!=archive["final"]["v_rad_s"]):
            raise ValueError("Original stopping state changed")
        if tick==72:
            break
        request=access.loaded.payload.torque(ctrl,q,v,fb.KP*(target-q)-fb.KD*v,None,delta=delta,payload_kg=.25)
        applied=np.clip(request,-10.,10.)
        static=joint_torques(plant,q,density,tip_force_n=.25*gravity_vector())
        residual=(applied-static)[axes].tolist()
        if old_tick-12<=tick<old_tick:
            sample=old["samples"][tick-old_tick+12]
            if q.tolist()!=sample["q_rad"] or applied.tolist()!=sample["applied_nm"] or static.tolist()!=sample["static_nm"]:
                raise ValueError("Prior window changed")
        commands.append(dict(tick=tick,channel_residual_nm=residual,clipped=bool(np.any(applied!=request))))
        for _ in range(4):
            q,v=fb.midpoint_step(plant,q,v,applied,1/192,plant_acceleration=solve)
            if not plant.within_limits(q,tol=0.) or not np.isfinite([q,v]).all():
                raise ValueError("Unexpected travel or numerical failure in extension")
    first=windows(poses,commands,signal["registered_sensor_error_nm"])
    if first["kinematic"]!=archive["verification"]["first_confirmed_tick"]:
        raise ValueError("Archived dwell decision changed")
    return dict(original_stop_tick=old_tick,original_hold_status=old["hold_status"],first_end_ticks=first,
                poses=poses,commands=commands,last_state=access.bracket.snapshot((q,v)),sensor_readings=None)


def study():
    with ProcessPoolExecutor(max_workers=2) as pool:
        cases=dict(zip(("matched","stale"),pool.map(run,("matched","stale")),strict=True))
    return fb.bc.seal(dict(schema="daedalus.bc_combined_hold.v1",source_sha256=SOURCE_SHA,control_hz=48,plant_hz=192,
        budget_ticks=72,window_ticks=12,position_limit_m=.0005,speed_limit_m_s=.001,command_residual_limit_nm=.001,
        channels=["j2_shoulder","j3_elbow"],cases=cases,scope="Full holds run through tick 72 regardless of early "
        "eligibility. Thirteen TCP observations and twelve pose-matched applied torque residuals form each "
        "250 ms window. The command criterion is a simulated diagnostic. No torque readings or hardware qualification."))


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
