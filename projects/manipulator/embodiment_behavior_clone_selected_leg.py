"""Switch from midpoint integral feedback to selected-wall compensation on the second leg."""
from concurrent.futures import ProcessPoolExecutor
from functools import partial
import json
import numpy as np
from . import embodiment_behavior_clone_release_selection as previous

fb,access,extension=previous.fb,previous.access,previous.extension
SOURCE="embodiment-behavior-clone-release-selection-v1.json"
SOURCE_SHA="9c0a2e440d8cf35e678f9e63224885c36805cfb6b05b033e53632605b533eaac"


def run(wall):
    src=fb.dynamics.load(SOURCE,SOURCE_SHA)
    release=fb.dynamics.load(previous.SOURCE,src["source_sha256"])
    first=fb.dynamics.load(extension.SOURCE,release["source_sha256"])
    mid=fb.dynamics.load(extension.prior.SOURCE,first["source_sha256"])
    leg=fb.dynamics.load(extension.prior.mid.SOURCE,mid["source_sha256"])
    plan=fb.dynamics.load(extension.prior.mid.leg.SOURCE,leg["source_sha256"])
    label=f"{wall}mm"
    choice=src["cases"][label]
    case=release["cases"][label]
    selected=choice["static_selection"]["selected_wall_mm"]
    if selected is None or not choice["kinematic_eligible"]:
        return dict(status="unreached")
    _,_,design,_,_,original,_=access.loaded.model.source.matched.inputs()
    plant,ctrl,old=(access.tare.beam.section_arm(original,(50,70,w)) for w in (wall,selected,2.5))
    start,target=(np.array(plan["poses"][str(i)]["q_rad"]) for i in (60,96))
    if (plan["ranked_pairs"][0]["stop_cost"]["segment_ticks"]!=[82,51] or
        fb.bc._digest(plant.model_dump(mode="json"))!=case["plant_sha256"]):
        raise ValueError("Changed route or plant")
    rho=access.loaded.model.source.DENSITY
    delta=access.loaded.model.yaw_delta(plant.link("base_column"),rho)
    solve=partial(access.loaded.payload.acceleration,delta=delta,payload_kg=.25)
    torque=partial(access.loaded.payload.torque,delta=delta,payload_kg=.25)
    q,v=(np.array(case["initial_state"][k]) for k in ("q_rad","v_rad_s"))
    for update in case["updates"]:
        err=start-q
        prior_command=np.clip(torque(old,q,v,fb.KP*err-fb.KD*v+np.array(update["integral_accel_rad_s2"]),None),-10.,10.)
        for _ in range(4):
            q,v=fb.midpoint_step(plant,q,v,prior_command,1/192,plant_acceleration=solve)
    if (q.tolist()!=case["final"]["q_rad"] or v.tolist()!=case["final"]["v_rad_s"] or
        prior_command[1:3].tolist()!=choice["command_window"][-1]["applied_nm"]):
        raise ValueError("Old command or handoff state mismatch")
    expected=np.clip(torque(ctrl,q,v,fb.KP*(start-q)-fb.KD*v,None),-10.,10.)
    refs=[fb.dynamics.quintic(start,target,i/51,51/48) for i in range(52)]
    opts=dict(steps=4,controller_payload_kg=.25,controller_arm=ctrl)
    stand=np.array(design["policies"]["learned"]["knots"][0]["q_rad"])
    first_applied=[]
    def observe(arm,q0,v0,applied,density):
        if not first_applied:
            first_applied.extend(applied.tolist())
        return solve(arm,q0,v0,applied,density)
    state,motion=access.loaded.simulate(plant,(q,v),refs,delta,observe,stand,**opts)
    if not np.array_equal(first_applied,expected):
        raise ValueError("New command differs at handoff")
    hold=None
    if motion["termination"]=="complete":
        z=np.zeros(plant.dof)
        state,hold=access.loaded.simulate(plant,state,[(target,z,z)]*73,delta,solve,stand,hold=True,**opts)
    trial=dict(last_state=access.bracket.snapshot(state),loaded=dict(hold=hold))
    if hold is not None and hold["termination"]=="confirmed":
        trial["loaded"]["release_state"]=trial["last_state"]
    jump=expected-prior_command
    axis=int(np.argmax(abs(jump)))
    return dict(plant_sha256=case["plant_sha256"],selected_wall_mm=selected,initial_state=case["final"],
        discarded_integral_accel_rad_s2=case["final_integral_accel_rad_s2"],last_hold_applied_nm=prior_command.tolist(),
        first_leg_applied_nm=first_applied,applied_jump_nm=jump.tolist(),max_jump_joint=plant.actuated_joints()[axis].name,
        max_abs_jump_nm=float(abs(jump[axis])),second_leg=motion,final_hold=hold,last_state=trial["last_state"],
        final_verification=access.tare.access.check_hold(plant,target,trial))


def study():
    with ProcessPoolExecutor(max_workers=2) as pool:
        cases=dict(zip(("2mm","3mm"),pool.map(run,(2,3)),strict=True))
    return fb.bc.seal(dict(schema="daedalus.bc_selected_leg.v1",source_sha256=SOURCE_SHA,cases=cases,
        plant_hz=192,controller_hz=48,payload_kg=.25,modeled_switch_latency_s=0.,
        scope="No reset of physical state. Clear the midpoint-model integral at the switch and use the selected "
        "model's PD computed torque throughout the 51-update move and final hold. Command jump is the change "
        "between successive applied commands across the boundary, including state evolution. Synthetic "
        "selection and switching use zero simulated time. Sensor acquisition, communication and physical "
        "switch latency are unmeasured. No downstream task replay."))


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
