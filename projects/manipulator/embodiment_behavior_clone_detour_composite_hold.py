"""Matched first hold from the archived original and composite outbound arrivals."""
import json
import numpy as np
from . import embodiment_behavior_clone_detour_composite_replay as outbound
from . import embodiment_behavior_clone_detour_hold as archive

SOURCE = ("embodiment-behavior-clone-detour-composite-replay-v1.json",
          "2f5fdd000ca0b0bce336a6b220d31fd98b1008802b38d385ad5ceb789a9fab3e")


def composite_hold(src, geometry, protocol, *, composite_controller=False, plant_wall_case="nominal"):
    leg = outbound.leg
    access, fb = leg.hold.access,leg.hold.fb
    _,_,policy,_,_,base,_ = access.loaded.model.source.matched.inputs()
    dims = geometry["dimensions_mm"]
    arm = access.tare.beam.section_arm(base,dims)
    ctrl = arm if composite_controller else access.tare.beam.section_arm(base,(50,70,src["controller_wall_mm"]))
    if fb.bc._digest(ctrl.model_dump(mode="json"))!=src["controller_sha256"] or fb.bc._digest(arm.model_dump(mode="json"))!=geometry["section_design_sha256"]:
        raise ValueError("Arm identity differs")
    prop = geometry["cases"]["nominal"]
    if fb.bc._digest(prop)!=src["nominal_rigid_properties_sha256"]:
        raise ValueError("Composite properties differ")
    actual=geometry["cases"][plant_wall_case]
    if fb.bc._digest(actual)!=src.get("physical_rigid_properties_sha256",src["nominal_rigid_properties_sha256"]):
        raise ValueError("Physical hold properties differ")
    origin = src["cases"]["composite"]
    arrival = origin["actual_final"]
    if origin["motion"]["termination"]!="complete":
        return dict(status="unreached",release_eligible=False)
    q,v = [np.array(arrival[k]) for k in ("q_rad","v_rad_s")]
    if q.tolist()!=origin["motion"]["control_tick_q_rad"][-1]:
        raise ValueError("Last control pose differs from hold initial state")
    initial = access.bracket.snapshot((q,v))
    carried = src["frozen_integral_rad_s2"]
    integral = np.array(carried)
    caps = np.array(protocol["caps_rad_s2"])
    caps[4] = 5.3
    _,target,_ = leg.protocol()
    pose0 = leg.stop.mid.leg.observe(arm,(q,v),target)
    if pose0!=arrival:
        raise ValueError("Hold target or terminal velocity differs")
    poses,commands = [dict(tick=0,**pose0)],[]
    delta = access.loaded.model.yaw_delta(ctrl.link("base_column"),2700.)
    def terms(q,v):
        return outbound.plant.plant_terms(arm,q,v,actual,src["physical_payload_kg"])
    def solve(arm,pos,vel,tau,density):
        mat,g,c = terms(pos,vel)
        return np.linalg.solve(mat,tau-g-c)
    lo,hi = [np.array([getattr(j,k) for j in arm.actuated_joints()]) for k in ("lower_limit","upper_limit")]
    travel = float(min(np.min(q-lo),np.min(hi-q)))
    failure = None
    first = dict(kinematic=None,command=None,combined=None)
    for tick in range(72):
        integral = np.clip(integral+protocol["ki_s3"]*(target-q)/48,-caps,caps)
        demanded=fb.KP*(target-q)-13.2*v+integral
        if composite_controller:
            mat,g,c=outbound.plant.plant_terms(ctrl,q,v,prop,src["controller_payload_kg"])
            request=mat@demanded+g+c
        else:
            request=access.loaded.payload.torque(ctrl,q,v,demanded,None,delta=delta,
                                                payload_kg=src["controller_payload_kg"])
        if not np.isfinite(request).all():
            failure = dict(reason="nonfinite_command",tick=tick)
            break
        applied=np.clip(request,-10,10)
        static=terms(q,np.zeros_like(v))[1]
        commands.append(dict(tick=tick,integral_rad_s2=integral.tolist(),requested_nm=request.tolist(),
                             applied_nm=applied.tolist(),channel_residual_nm=(applied-static)[1:3].tolist()))
        for sub in range(4):
            q,v=fb.midpoint_step(arm,q,v,applied,1/192,plant_acceleration=solve)
            if not np.isfinite([q,v]).all():
                raise ValueError("Nonfinite substep")
            travel=min(travel,float(min(np.min(q-lo),np.min(hi-q))))
            if travel<0:
                failure=dict(reason="joint_travel",tick=tick,substep=sub+1)
                break
        if failure:
            break
        poses.append(dict(tick=tick+1,**leg.stop.mid.leg.observe(arm,(q,v),target)))
        first=leg.hold.combined.windows(poses,commands,protocol["command_residual_limit_nm"])
        if first["combined"] is not None:
            break
    stand=np.array(policy["policies"]["learned"]["knots"][0]["q_rad"])
    clearance=access.loaded.settle.replay.clearance.compare(arm,stand,[np.array(p["q_rad"]) for p in poses],
                                                          [target]*len(poses),failure is None)
    clips=sum(c["requested_nm"]!=c["applied_nm"] for c in commands)
    eligible=(first["combined"] is not None and not failure and clips==0 and origin["motion"]["clipped_updates"]==0
              and clearance["observed_sampled_pass"] and origin["motion"]["clearance"]["observed_sampled_pass"])
    final=access.bracket.snapshot((q,v))
    return dict(status="released" if eligible else failure["reason"] if failure else "budget_exhausted" if first["combined"] is None else "gate_failed",
                initial_state=initial,final_state=final,release_state=final if eligible else None,release_eligible=eligible,
                carried_integral_rad_s2=carried,final_integral_rad_s2=integral.tolist(),first_end_ticks=first,
                poses=poses,commands=commands,failure=failure,clearance=clearance,clipped_updates=clips,
                integral_cap_updates=sum(np.any(abs(np.array(c["integral_rad_s2"]))==caps).item() for c in commands),
                torque_headroom_nm=10.-max(np.max(abs(np.array(c["requested_nm"]))) for c in commands),
                min_joint_travel_margin_rad=travel)


def study():
    read=outbound.plant.prior.fb.dynamics.load
    src=read(*SOURCE)
    control=read(*outbound.CONTROL)["cases"]["2mm"]["275"]
    if control["motion"]["arrival"]!=src["cases"]["original"]["actual_final"] or src["frozen_integral_rad_s2"]!=control["motion"]["frozen_integral_rad_s2"]:
        raise ValueError("Original continuation differs")
    original=archive.run(2,damping=13.2,arrival=control["motion"],plant_payload_kg=.275,controller_payload_kg=.25)
    if original!=control["hold"]:
        raise ValueError("Original hold replay differs")
    geometry=next(g for g in read(*outbound.plant.SOURCE)["candidates"] if g["dimensions_mm"]==[70,100,1.4])
    protocol=read(*outbound.leg.extension.SOURCE)
    alternate=composite_hold(src,geometry,protocol)
    return outbound.plant.prior.fb.bc.seal(dict(schema="daedalus.bc_detour_composite_hold.v1",
        source_sha256=SOURCE[1],control_sha256=outbound.CONTROL[1],controller_protocol_sha256=outbound.leg.extension.SOURCE[1],
        control_hz=48,plant_hz=192,budget_updates=72,controller_payload_kg=.25,physical_payload_kg=.275,
        gains=[outbound.leg.hold.fb.KP,13.2,protocol["ki_s3"]],command_residual_limit_nm=protocol["command_residual_limit_nm"],
        cases=dict(original=original,composite=alternate),
        scope="Same fixed midpoint-wall controller, each plant's exact release pose and velocity from outbound, "
        "same carried integral. Twelve consecutive commands and thirteen motion samples required. Shoulder and elbow "
        "command residuals use each actual modeled plant's static gravity, only for scoring. No physical sensors, "
        "contact dynamics, composite stress replay, or longer hold assessed."))


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
