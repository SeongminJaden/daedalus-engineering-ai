"""Bounded integral action during a hold on an unidentified 2 or 3 mm plant."""
from concurrent.futures import ProcessPoolExecutor
from functools import partial
import json
import numpy as np
from . import embodiment_behavior_clone_midwall as mid

fb, access = mid.fb, mid.access
SOURCE = "embodiment-behavior-clone-midwall-v1.json"
SOURCE_SHA = "1e018e6b0327e2a16aca777942bdda03866e465d343751f1bcbcfc434872f631"
KI = 48.
CAP = 3.


def integral_update(acceleration, error):
    return np.clip(acceleration+KI*error/fb.HZ,-CAP,CAP)


def run(wall):
    src=fb.dynamics.load(SOURCE,SOURCE_SHA)
    old=src["cases"][f"{wall}mm"]
    _,_,design,_,_,original,_=access.loaded.model.source.matched.inputs()
    controller=access.tare.beam.section_arm(original,(50,70,2.5))
    plant=access.tare.beam.section_arm(original,(50,70,wall))
    if (fb.bc._digest(controller.model_dump(mode="json"))!=old["controller_sha256"] or
        fb.bc._digest(plant.model_dump(mode="json"))!=old["plant_sha256"] or old["motion"]["termination"]!="complete"):
        raise ValueError("Changed plant, controller or starting state")
    q,v=(np.array(old["arrival"][k]) for k in ("q_rad","v_rad_s"))
    target=np.array(src["target_q_rad"])
    stand=np.array(design["policies"]["learned"]["knots"][0]["q_rad"])
    density=access.loaded.model.source.DENSITY
    delta=access.loaded.model.yaw_delta(controller.link("base_column"),density)
    solve=partial(access.loaded.payload.acceleration,delta=delta,payload_kg=.25)
    joints=plant.actuated_joints()
    lower=np.array([j.lower_limit for j in joints])
    upper=np.array([j.upper_limit for j in joints])
    travel=float(np.min(np.minimum(q-lower,upper-q)))
    feedback=np.zeros(plant.dof)
    poses,trace,updates=[],[],[]
    termination="budget_exhausted"
    for tick in range(73):
        obs=mid.leg.observe(plant,(q,v),target)
        poses.append(q.copy())
        trace.append(dict(tick=tick,position_norm_m=obs["position_error_m"],speed_m_s=obs["tcp_speed_m_s"]))
        if access.loaded.settle.rule.dwell(trace)["ever_qualified"]:
            termination="confirmed"
            break
        if tick==72:
            break
        error=target-q
        feedback=integral_update(feedback,error)
        request=access.loaded.payload.torque(controller,q,v,fb.KP*error-fb.KD*v+feedback,None,delta=delta,payload_kg=.25)
        applied=np.clip(request,-10.,10.)
        updates.append(dict(tick=tick,integral_accel_rad_s2=feedback.tolist(),requested_nm=request.tolist(),
                            torque_clipped=bool(np.any(applied!=request)),at_integral_cap=bool(np.any(abs(feedback)==CAP))))
        for _ in range(4):
            q,v=fb.midpoint_step(plant,q,v,applied,1/192,plant_acceleration=solve)
            if not np.isfinite([q,v]).all():
                raise ValueError("Nonfinite state")
            travel=min(travel,float(np.min(np.minimum(q-lower,upper-q))))
            if travel<0:
                termination="joint_travel"
                break
        if termination=="joint_travel":
            break
    clearance=access.loaded.settle.replay.clearance.compare(plant,stand,poses,[target]*len(poses),termination!="joint_travel")
    return dict(plant_sha256=old["plant_sha256"],controller_sha256=old["controller_sha256"],arrival=old["arrival"],
                termination=termination,dwell=access.loaded.settle.rule.dwell(trace),trace=trace,updates=updates,
                final=mid.leg.observe(plant,(q,v),target),min_joint_travel_margin_rad=travel,clearance=clearance,
                clipped_updates=sum(r["torque_clipped"] for r in updates),integral_cap_updates=sum(r["at_integral_cap"] for r in updates),
                min_torque_headroom_nm=10.-max(max(abs(np.array(r["requested_nm"]))) for r in updates),
                control_verification=old["verification"])


def study():
    with ProcessPoolExecutor(max_workers=2) as pool:
        cases=dict(zip(("2mm","3mm"),pool.map(run,(2,3)),strict=True))
    return fb.bc.seal(dict(schema="daedalus.bc_midwall_integral.v1",source_sha256=SOURCE_SHA,
        controller_wall_mm=2.5,payload_kg=.25,controller_hz=48,plant_hz=192,kp_s2=fb.KP,kd_s=fb.KD,
        ki_s3=KI,per_joint_integral_accel_cap_rad_s2=CAP,torque_limit_nm=10.,hold_budget_ticks=72,cases=cases,
        scope="One illustrative gain and cap fixed before replay, unchanged across plants. Integrator starts "
              "at zero at arrival and accumulates observed joint error once per update, clipped independently "
              "per joint. The controller receives no installed wall label. Rigid dynamics, sampled outer-box "
              "clearance, no sensor reading, manipulation or hardware qualification."))


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
