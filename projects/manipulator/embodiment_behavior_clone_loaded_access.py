"""Loaded aligned plant with an unchanged unloaded controller during approach and hold."""
from functools import partial
import json
import numpy as np
from core.assembly import forward_kinematics, position_jacobian
from . import embodiment_behavior_clone_payload_terms as payload
from . import embodiment_behavior_clone_access_settling as settle
from . import embodiment_behavior_clone_access_matched as matched

fb, model = payload.fb, payload.model
SOURCE = "embodiment-behavior-clone-payload-terms-v1.json"
SOURCE_SHA = "3ecd05bce2037129f0f74b8a8122ba5874241dd39fb2fb1dd1bb59ca17d60e4a"
STEPS = 4


def simulate(arm,state,refs,delta,solve,stand_start,hold=False,*,steps=STEPS,controller_payload_kg=0.,record_poses=False,controller_arm=None,payload_update=None,inverse_model=None):
    if steps not in (4,8) or not np.isfinite(controller_payload_kg) or controller_payload_kg<0:
        raise ValueError("Unsupported integration rate or controller mass")
    if inverse_model is not None and payload_update is not None:
        raise ValueError("Custom inverse model cannot adopt a separate payload update")
    torque=(partial(payload.torque,payload_kg=controller_payload_kg) if controller_payload_kg else model.torque)
    command_arm = arm if controller_arm is None else controller_arm
    command_delta = delta if controller_arm is None else model.yaw_delta(command_arm.link("base_column"),model.source.DENSITY)
    applied_prefix=[]
    q,v=state
    states,commands,trace=[],[],[]
    peak=0.
    clips=0
    status="budget_exhausted" if hold else "complete"
    failure=None
    for i,(goal,speed,accel) in enumerate(refs):
        states.append(q.copy())
        commands.append(goal)
        error=forward_kinematics(arm,q).tool_position()-forward_kinematics(arm,goal).tool_position()
        trace.append(dict(tick=i,position_norm_m=float(np.linalg.norm(error)),position_error_base_m=error.tolist(),
                          speed_m_s=float(np.linalg.norm(position_jacobian(arm,q)@v))))
        if hold and settle.rule.dwell(trace)["ever_qualified"]:
            status="confirmed"
            break
        if i==len(refs)-1:
            break
        if payload_update is not None and i==payload_update[0]:
            updated=payload_update[1](np.array(states),np.array(applied_prefix))
            if not np.isfinite(updated) or updated<0:
                raise ValueError("Invalid updated controller payload")
            torque=partial(payload.torque,payload_kg=updated)
        demanded=accel+fb.KP*(goal-q)+fb.KD*(speed-v)
        request=(torque(command_arm,q,v,demanded,None,delta=command_delta) if inverse_model is None
                 else inverse_model(q,v,demanded))
        if not np.isfinite(request).all():
            status="nonfinite_request"
            failure=dict(tick=i)
            break
        peak=max(peak,float(np.max(abs(request))))
        applied=np.clip(request,-10.,10.)
        if payload_update is not None and i<payload_update[0]:
            applied_prefix.append(applied.copy())
        clips+=int(np.any(request!=applied))
        for substep in range(1,steps+1):
            q,v=fb.midpoint_step(arm,q,v,applied,1/(fb.HZ*steps),plant_acceleration=solve)
            if not np.isfinite([q,v]).all():
                status="nonfinite_state"
                failure=dict(tick=i,substep=substep)
                break
            if not arm.within_limits(q,tol=0.):
                status="joint_travel"
                failure=dict(tick=i,substep=substep,q_rad=q.tolist(),v_rad_s=v.tolist(),
                    failed_joints=[j.name for x,j in zip(q,arm.actuated_joints(),strict=True) if not j.lower_limit<=x<=j.upper_limit])
                break
        if failure is not None:
            break
    geometric=settle.replay.clearance.compare(arm,stand_start,states,commands,failure is None)
    result=dict(termination=status,failure=failure,trace=trace,clipped_updates=clips,requested_headroom_nm=10.-peak,
        tracking_rms_m=float(np.sqrt(np.mean([s["position_norm_m"]**2 for s in trace]))),clearance=geometric)
    if record_poses:
        result["control_tick_q_rad"]=[pose.tolist() for pose in states]
    if hold:
        result["dwell"]=settle.rule.dwell(trace)
    return (q,v),result


def run_loaded_state(arm,start,end,stand_start,plant_payload_kg,*,steps=STEPS,controller_payload_kg=0.,controller_arm=None):
    delta=model.yaw_delta(arm.link("base_column"),model.source.DENSITY)
    solve=partial(payload.acceleration,delta=delta,payload_kg=plant_payload_kg)
    refs=[fb.dynamics.quintic(start,end,i/96,2.) for i in range(97)]
    options=dict(steps=steps,controller_payload_kg=controller_payload_kg,controller_arm=controller_arm)
    state,approach=simulate(arm,(start,np.zeros(arm.dof)),refs,delta,solve,stand_start,**options)
    row=dict(approach=approach,hold=None)
    if approach["termination"]=="complete":
        zeros=np.zeros(arm.dof)
        row["entry"]=dict(q_rad=state[0].tolist(),v_rad_s=state[1].tolist())
        state,row["hold"]=simulate(arm,state,[(end,zeros,zeros)]*(settle.MAX_HOLD_TICKS+1),delta,solve,stand_start,True,**options)
        if row["hold"]["termination"]=="confirmed":
            row["release_state"]=dict(q_rad=state[0].tolist(),v_rad_s=state[1].tolist())
    return state,row


def run_loaded(*args,**kwargs):
    return run_loaded_state(*args,**kwargs)[1]


def study():
    src=fb.dynamics.load(SOURCE,SOURCE_SHA)
    access=fb.dynamics.load(settle.replay.SOURCE,settle.replay.SOURCE_SHA)
    direct=fb.dynamics.load(settle.SOURCE,settle.SOURCE_SHA)
    settled=fb.dynamics.load(matched.SOURCE,matched.SOURCE_SHA)
    _,_,pair,_,_,arm,key=model.source.matched.inputs()
    start,end=np.asarray(access["routes"]["direct"]["knots_rad"])
    if (key!=src["plant_sha256"] or access["plant_sha256"]!=key or direct["source_sha256"]!=settle.replay.SOURCE_SHA
        or settled["source_sha256"]!=settle.SOURCE_SHA or src["payload_com_tool_m"]!=[0.,0.,0.] or src["payload_kg"]!=.25):
        raise ValueError("Changed arm, approach or point load")
    control=direct["rates_hz"]["192"]
    old=settled["rates_hz"]["192"]
    if old["handoff_sha256"]!=fb.bc._digest(control["handoff"]):
        raise ValueError("Unloaded dwell does not continue the control approach")
    stand_start=np.array(pair["policies"]["learned"]["knots"][0]["q_rad"])
    row=run_loaded(arm,start,end,stand_start,src["payload_kg"])
    return fb.bc.seal(dict(schema="daedalus.bc_loaded_access.v1",payload_terms_sha256=SOURCE_SHA,
        access_sha256=settle.replay.SOURCE_SHA,zero_access_sha256=settle.SOURCE_SHA,zero_hold_sha256=matched.SOURCE_SHA,
        plant_sha256=key,plant_hz=192,controller_hz=48,controller_payload_kg=0.,plant_payload_kg=src["payload_kg"],
        hold_budget_s=settle.MAX_HOLD_TICKS/fb.HZ,loaded=row,unloaded=dict(approach=control["approach"],hold=old["hold"]),
        scope="Point load rigidly attached at TCP from the initial calibration posture at rest. Same aligned "
              "unloaded feedback torque law, gains and ceilings. Hold starts only after a completed 96-update "
              "approach and uses the archived position/speed rule, at most 72 additional updates. Clearance "
              "checks are diagnostic outer boxes at observed controller ticks; simulated contacts exert no force. "
              "No loaded task execution, load compensation, flexible dynamics or physical validation."))


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
