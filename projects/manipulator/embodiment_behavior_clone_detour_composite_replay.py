"""Paired outbound detour: archived original arm and mass-closed composite under frozen feedback."""
import json
import numpy as np
from . import embodiment_behavior_clone_detour_motion as leg
from . import embodiment_behavior_clone_detour_composite_plant as plant

SOURCE = ("embodiment-behavior-clone-detour-composite-plant-v1.json",
          "666d0f6731950685a96ee3451e8d974df691b8b9f21dc267edc1f5d2accf6976")
CONTROL = ("embodiment-behavior-clone-detour-payload-v1.json",
           "4f91824f1de8cf048cea6612420a6e288426d4077075ad86d8d2654321b89099")


def paired_motion(control_source, controller_payload_kg):
    fb,access=leg.hold.fb,leg.hold.access
    controls=fb.dynamics.load(*control_source)
    reference=controls["cases"]["2mm"]["275"]["motion"]
    verified=fb.dynamics.load(*SOURCE)
    composite=fb.dynamics.load(*plant.SOURCE)
    dims=[70,100,1.4]
    (design,)=[r for r in composite["candidates"] if r["dimensions_mm"]==dims]
    case=design["cases"]["nominal"]
    (receipt,)=[r for r in verified["rows"] if r["section"]==dims and r["wall_case"]=="nominal"]
    if verified["source_sha256"]!=plant.SOURCE[1] or receipt["rigid_properties_sha256"]!=fb.bc._digest(case):
        raise ValueError("Composite plant identity differs")
    _,_,policy,_,_,base,_=access.loaded.model.source.matched.inputs()
    ctrl=access.tare.beam.section_arm(base,(50,70,2.5))
    stand=np.array(policy["policies"]["learned"]["knots"][0]["q_rad"])
    start,target,n=leg.protocol()
    integral=np.array(reference["frozen_integral_rad_s2"])
    refs=[]
    for i in range(n+1):
        q,v,a=fb.dynamics.quintic(start,target,i/n,n/fb.HZ)
        refs.append((q,v,a+integral))
    initial=tuple(np.array(reference["initial_state"][k]) for k in ("q_rad","v_rad_s"))
    rows={}
    for label,section in (("original",(50,70,2)),("composite",dims)):
        arm=access.tare.beam.section_arm(base,section)
        if label=="composite" and fb.bc._digest(arm.model_dump(mode="json"))!=design["section_design_sha256"]:
            raise ValueError("Section mismatch")
        delta=access.loaded.model.yaw_delta(arm.link("base_column"),2700.)
        applied=[]
        evaluations=0
        def solve(arm,q,v,tau,density):
            nonlocal evaluations
            if evaluations%8==0:
                applied.append(tau.tolist())
            evaluations+=1
            if label=="original":
                return access.loaded.payload.acceleration(arm,q,v,tau,density,delta=delta,payload_kg=.275)
            M,G,C=plant.plant_terms(arm,q,v,case,.275,density=density)
            return np.linalg.solve(M,tau-G-C)
        state,motion=access.loaded.simulate(arm,initial,refs,delta,solve,stand,steps=4,controller_payload_kg=controller_payload_kg,
                                           controller_arm=ctrl,record_poses=True)
        final=leg.stop.mid.leg.observe(arm,state,target)
        if label=="original" and (motion!=reference["motion"] or final!=reference["arrival"] or applied!=reference["applied_commands_nm"]):
            raise ValueError("Original closed-loop archive mismatch")
        rows[label]=dict(motion=motion,actual_final=final,applied_commands_nm=applied,
                         peak_tracking_m=max(p["position_norm_m"] for p in motion["trace"]))
    if rows["original"]["applied_commands_nm"][0]!=rows["composite"]["applied_commands_nm"][0]:
        raise ValueError("First command differs before feedback divergence")
    return fb.bc.seal(dict(schema="daedalus.bc_detour_composite_replay.v1",source_sha256=SOURCE[1],
        baseline_sha256=control_source[1],reference_sha256=leg.DETOUR[1],nominal_rigid_properties_sha256=receipt["rigid_properties_sha256"],
        initial_state=reference["initial_state"],frozen_integral_rad_s2=integral.tolist(),controller_sha256=fb.bc._digest(ctrl.model_dump(mode="json")),
        command_reference_sha256=fb.bc._digest([[x.tolist() for x in r] for r in refs]),
        physical_payload_kg=.275,controller_payload_kg=controller_payload_kg,controller_wall_mm=2.5,controller_hz=48,plant_hz=192,
        planned_updates=n,cases=rows,scope="Same closed-loop reference and controller, 275 g at TCP, "+f"{controller_payload_kg*1000:g} g fixed compensation. "
        "Applied torques may diverge with actual feedback. Nominal composite in original kinematic frames; "
        "clearance is the existing outer-box diagnostic, including a full-length stock proxy. No contact forces, "
        "sampled redesigned structural loads, hold qualification or physical attachment validation."))


def study():
    return paired_motion(CONTROL,.25)


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
