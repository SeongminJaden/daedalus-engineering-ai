"""Evaluate one fixed 2.5 mm controller on the two candidate physical walls."""
from concurrent.futures import ProcessPoolExecutor
from functools import partial
import json
import numpy as np
from core.assembly import forward_kinematics, gravity_vector, joint_torques
from . import embodiment_behavior_clone_calibration_leg as leg

fb, access = leg.fb, leg.access
SOURCE = "embodiment-behavior-clone-calibration-leg-v1.json"
SOURCE_SHA = "1c9b6cf7f517e5a87de1eaf8da8d30b88bbe8e6a6de91d8f2767cbed0feb1e10"


def run(wall):
    if wall not in (2,3):
        raise ValueError("Unsupported installed wall")
    baseline=fb.dynamics.load(SOURCE,SOURCE_SHA)
    plan=fb.dynamics.load(leg.SOURCE,baseline["source_sha256"])
    old=fb.dynamics.load(leg.previous.thin.SOURCE,plan["source_sha256"])
    _,_,design,_,_,original,_=access.loaded.model.source.matched.inputs()
    controller=access.tare.beam.section_arm(original,(50,70,2.5))
    plant=access.tare.beam.section_arm(original,(50,70,wall))
    plant_key=fb.bc._digest(plant.model_dump(mode="json"))
    if plant_key!=old["sections"][str(wall)]["arm_sha256"] or plan["ranked_pairs"][0]["ticks"]!=[0,60]:
        raise ValueError("Changed experiment design")
    start,target=[np.array(plan["poses"][str(t)]["q_rad"]) for t in (0,60)]
    zero=np.zeros(plant.dof)
    stand=np.array(design["policies"]["learned"]["knots"][0]["q_rad"])
    rho=access.loaded.model.source.DENSITY
    delta=access.loaded.model.yaw_delta(plant.link("base_column"),rho)
    solve=partial(access.loaded.payload.acceleration,delta=delta,payload_kg=.25)
    options=dict(steps=4,controller_payload_kg=.25,controller_arm=controller)
    refs=[fb.dynamics.quintic(start,target,i/82,82/48) for i in range(83)]
    state,motion=access.loaded.simulate(plant,(start,zero),refs,delta,solve,stand,**options)
    arrival=leg.observe(plant,state,target)
    hold=None
    last_issue={}
    calls=0
    def record(arm,q,v,tau,density):
        nonlocal calls
        if calls%8==0:
            last_issue.update(tick=calls//8,q_rad=q.tolist(),applied_nm=tau.tolist())
        calls+=1
        return solve(arm,q,v,tau,density)
    if motion["termination"]=="complete":
        state,hold=access.loaded.simulate(plant,state,[(target,zero,zero)]*73,delta,record,stand,hold=True,**options)
    if last_issue:
        residual=np.array(last_issue["applied_nm"])-joint_torques(plant,last_issue["q_rad"],rho,tip_force_n=.25*gravity_vector())
        last_issue["shoulder_elbow_applied_minus_static_nm"]=residual[1:3].tolist()
    trial=dict(last_state=access.bracket.snapshot(state),loaded=dict(hold=hold))
    if hold is not None and hold["termination"]=="confirmed":
        trial["loaded"]["release_state"]=trial["last_state"]
    return dict(plant_sha256=plant_key,controller_sha256=fb.bc._digest(controller.model_dump(mode="json")),
                motion=motion,arrival=arrival,hold=hold,final=leg.observe(plant,state,target),
                verification=access.tare.access.check_hold(plant,target,trial),last_hold_issue=last_issue or None,
                commanded_base_tool_transform=forward_kinematics(controller,target).tool.tolist())


def study():
    with ProcessPoolExecutor(max_workers=2) as pool:
        cases=dict(zip(("2mm","3mm"),pool.map(run,(2,3)),strict=True))
    if cases["2mm"]["controller_sha256"]!=cases["3mm"]["controller_sha256"]:
        raise ValueError("Controller must be identical across cases")
    baseline=fb.dynamics.load(SOURCE,SOURCE_SHA)
    return fb.bc.seal(dict(schema="daedalus.bc_midwall.v1",source_sha256=SOURCE_SHA,controller_wall_mm=2.5,
        plant_hz=192,controller_hz=48,payload_kg=.25,target_q_rad=baseline["target_q_rad"],cases=cases,
        scope="Identical fixed controller, known TCP mass, gains and references across a synthetic pair. "
        "Physical wall label selects only the evaluation plant. Position/speed dwell, geometric clearances "
        "and torque residuals are diagnostic. No installed-wall identification, simulated sensing or task continuation."))


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
