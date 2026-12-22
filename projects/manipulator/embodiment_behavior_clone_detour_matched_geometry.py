"""Replace midpoint stock inverse dynamics with full composite inverse dynamics."""
import json
import numpy as np
from . import embodiment_behavior_clone_detour_composite_known_start as timing

SOURCE=("embodiment-behavior-clone-detour-composite-known-start-v1.json",
        "4db073a8678b1f1bc92d657ddd4b64c92cbf41fd69e5449c73726c244ffda673")


def run(*, zero_integral=False, composite_controller=True, controller_payload_kg=.275, first_interval_fit=None, fit_delay_ticks=0, plant_wall_case="nominal"):
    if fit_delay_ticks not in (0,1) or (fit_delay_ticks and first_interval_fit is None):
        raise ValueError("Expected an immediate or one-command-delayed first interval fit")
    if not np.isfinite(controller_payload_kg) or controller_payload_kg < 0:
        raise ValueError("Invalid controller payload")
    hold=timing.timing.prior
    out=hold.outbound
    leg=out.leg
    fb,access=leg.hold.fb,leg.hold.access
    read=fb.dynamics.load
    previous=read(*SOURCE)
    fixed=previous["outbound"]
    geometry=next(r for r in read(*out.plant.SOURCE)["candidates"] if r["dimensions_mm"]==[70,100,1.4])
    prop=geometry["cases"]["nominal"]
    plant_prop=geometry["cases"][plant_wall_case]
    _,_,policy,_,_,base,_=access.loaded.model.source.matched.inputs()
    arm=access.tare.beam.section_arm(base,geometry["dimensions_mm"])
    if (fb.bc._digest(arm.model_dump(mode="json"))!=geometry["section_design_sha256"] or
            fb.bc._digest(prop)!=fixed["nominal_rigid_properties_sha256"] or
            fixed["controller_payload_kg"]!=fixed["physical_payload_kg"] or fixed["physical_payload_kg"]!=.275):
        raise ValueError("Composite plant or known payload differs")
    initial=tuple(np.array(fixed["initial_state"][k]) for k in ("q_rad","v_rad_s"))
    inherited=np.array(fixed["frozen_integral_rad_s2"])
    carried=np.zeros_like(inherited) if zero_integral else inherited
    start,target,n=leg.protocol()
    refs=[]
    baseline_reference=[]
    kinematics=[]
    for i in range(n+1):
        q,v,a=fb.dynamics.quintic(start,target,i/n,n/fb.HZ)
        kinematics.append([x.tolist() for x in (q,v,a)])
        baseline_reference.append([x.tolist() for x in (q,v,a+inherited)])
        refs.append((q,v,a+carried))
    if fb.bc._digest(baseline_reference)!=fixed["command_reference_sha256"]:
        raise ValueError("Reference or integral mismatch")
    ctrl=arm if composite_controller else access.tare.beam.section_arm(base,(50,70,fixed["controller_wall_mm"]))
    ctrl_hash=fb.bc._digest(ctrl.model_dump(mode="json"))
    if not composite_controller and ctrl_hash!=fixed["controller_sha256"]:
        raise ValueError("Stock controller identity mismatch")
    history=[]
    checks=[]
    calls=0
    pending_mass=None
    def inverse(q,v,a):
        nonlocal controller_payload_kg, pending_mass
        if first_interval_fit is not None and len(history)==1:
            pending_mass=first_interval_fit(initial[0],initial[1],history[0]["applied_nm"],q)
            if not np.isfinite(pending_mass) or pending_mass < 0:
                raise ValueError("Invalid first-interval payload estimate")
        if pending_mass is not None and len(history)==1+fit_delay_ticks:
            controller_payload_kg=pending_mass
        if composite_controller:
            m,g,c=out.plant.plant_terms(arm,q,v,prop,controller_payload_kg)
            request=m@a+g+c
        else:
            request=access.loaded.payload.torque(ctrl,q,v,a,None,delta=delta,payload_kg=controller_payload_kg)
        history.append(dict(requested_nm=request.tolist(),demanded_acceleration_rad_s2=a.tolist()))
        if first_interval_fit is not None:
            history[-1]["controller_payload_kg"]=controller_payload_kg
            if len(history)==2+fit_delay_ticks:
                history[-1]["update_state"]=dict(q_rad=q.tolist(),v_rad_s=v.tolist())
        return request
    def solve(arm,q,v,tau,density):
        nonlocal calls
        m,g,c=out.plant.plant_terms(arm,q,v,plant_prop,.275,density=density)
        acceleration=np.linalg.solve(m,tau-g-c)
        if calls%8==0:
            history[-1]["applied_nm"]=tau.tolist()
            if np.array_equal(tau,history[-1]["requested_nm"]):
                checks.append(float(np.max(abs(acceleration-history[-1]["demanded_acceleration_rad_s2"]))))
        calls+=1
        return acceleration
    stand=np.array(policy["policies"]["learned"]["knots"][0]["q_rad"])
    delta=access.loaded.model.yaw_delta(arm.link("base_column"),2700.)
    state,motion=access.loaded.simulate(arm,initial,refs,delta,solve,stand,steps=4,controller_payload_kg=controller_payload_kg,
                                       controller_arm=ctrl,record_poses=True,inverse_model=inverse)
    arrival=leg.stop.mid.leg.observe(arm,state,target)
    config=dict(fixed,controller_payload_kg=controller_payload_kg,frozen_integral_rad_s2=carried.tolist(),controller_sha256=ctrl_hash,controller_wall_mm=1.4 if composite_controller else fixed["controller_wall_mm"],
                cases={"composite":dict(actual_final=arrival,motion=motion)})
    config["physical_rigid_properties_sha256"]=fb.bc._digest(plant_prop)
    result=hold.composite_hold(config,geometry,read(*leg.extension.SOURCE),composite_controller=composite_controller,
                               plant_wall_case=plant_wall_case)
    if result["status"]!="unreached" and (result["initial_state"]!={k:arrival[k] for k in ("q_rad","v_rad_s")}
            or result["carried_integral_rad_s2"]!=carried.tolist()):
        raise ValueError("Hold did not carry the outbound state")
    data=dict(
        composite_sha256=out.plant.SOURCE[1], section_sha256=geometry["section_design_sha256"],
        rigid_properties_sha256=fb.bc._digest(prop),command_reference_sha256=fb.bc._digest([[x.tolist() for x in r] for r in refs]),
        initial_state=fixed["initial_state"],frozen_integral_rad_s2=carried.tolist(),payload_kg=.275,
        controller_hz=48,plant_hz=192,motion=motion,arrival=arrival,commands=history,hold=result,
        max_unclipped_command_start_accel_error_rad_s2=max(checks,default=None))
    return data,fb.bc._digest(kinematics),previous["comparison"]["composite_from_start"]


def study():
    data,_,stock=run()
    return timing.timing.prior.outbound.plant.prior.fb.bc.seal(dict(
        schema="daedalus.bc_detour_matched_geometry.v1",source_sha256=SOURCE[1],**data,
        stock_controller_comparison=stock,
        scope="Only inverse-dynamics model changed on the nominal composite; same physical arm, known payload, reference, "
        "limits, feedback and carried integral as the midpoint-stock controller control. No retuning or reset. "
        "Rigid modeled plant, sample-based release and stock-box checks; no physical sensing, structural or hardware qualification."))


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
