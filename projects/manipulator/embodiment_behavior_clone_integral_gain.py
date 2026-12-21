"""One fixed integral gain contrast within the original 72-update calibration hold."""
from concurrent.futures import ProcessPoolExecutor
from functools import partial
import json
import numpy as np
from core.assembly import gravity_vector,joint_torques
from . import embodiment_behavior_clone_integral_extension as extension
from . import embodiment_behavior_clone_combined_hold as gate

fb,access,prior=extension.fb,extension.access,extension.prior
KI=64.


def run(wall):
    parent=fb.dynamics.load(extension.SOURCE,extension.SOURCE_SHA)
    mid=fb.dynamics.load(prior.SOURCE,parent["source_sha256"])
    baseline=parent["cases"][f"{wall}mm"]
    _,_,design,_,_,original,_=access.loaded.model.source.matched.inputs()
    controller=access.tare.beam.section_arm(original,(50,70,2.5))
    plant=access.tare.beam.section_arm(original,(50,70,wall))
    if (fb.bc._digest(controller.model_dump(mode="json"))!=baseline["controller_sha256"] or
        fb.bc._digest(plant.model_dump(mode="json"))!=baseline["plant_sha256"] or parent["ki_s3"]!=48.):
        raise ValueError("Changed gain control or installed geometry")
    density=access.loaded.model.source.DENSITY
    delta=access.loaded.model.yaw_delta(controller.link("base_column"),density)
    solve=partial(access.loaded.payload.acceleration,delta=delta,payload_kg=.25)
    q,v=(np.array(baseline["arrival"][k]) for k in ("q_rad","v_rad_s"))
    target=np.array(mid["target_q_rad"])
    stand=np.array(design["policies"]["learned"]["knots"][0]["q_rad"])
    lo,hi=np.array([(j.lower_limit,j.upper_limit) for j in plant.actuated_joints()]).T
    travel=float(min(np.minimum(q-lo,hi-q)))
    acc=np.zeros(plant.dof)
    poses,readings,commands=[],[],[]
    status="budget_exhausted"
    for tick in range(73):
        poses.append(q.copy())
        obs=prior.mid.leg.observe(plant,(q,v),target)
        readings.append(dict(tick=tick,position_error_m=obs["position_error_m"],tcp_speed_m_s=obs["tcp_speed_m_s"]))
        first=gate.windows(readings,commands,.001)
        if first["combined"] is not None:
            status="confirmed"
            break
        if tick==72:
            break
        err=target-q
        acc=np.clip(acc+KI*err/48,-prior.CAP,prior.CAP)
        request=access.loaded.payload.torque(controller,q,v,fb.KP*err-fb.KD*v+acc,None,delta=delta,payload_kg=.25)
        applied=np.clip(request,-10.,10.)
        static=joint_torques(plant,q,density,tip_force_n=.25*gravity_vector())
        commands.append(dict(tick=tick,integral_accel_rad_s2=acc.tolist(),requested_nm=request.tolist(),
            channel_residual_nm=(applied-static)[1:3].tolist(),clipped=bool(np.any(request!=applied)),
            at_integral_cap=bool(np.any(abs(acc)==prior.CAP))))
        for _ in range(4):
            q,v=fb.midpoint_step(plant,q,v,applied,1/192,plant_acceleration=solve)
            if not np.isfinite([q,v]).all():
                raise ValueError("Nonfinite state")
            travel=min(travel,float(min(np.minimum(q-lo,hi-q))))
            if travel<0:
                status="joint_travel"
                break
        if status=="joint_travel":
            break
    clearance=access.loaded.settle.replay.clearance.compare(plant,stand,poses,[target]*len(poses),status!="joint_travel")
    return dict(plant_sha256=baseline["plant_sha256"],controller_sha256=baseline["controller_sha256"],
                arrival=baseline["arrival"],original_status=baseline["termination"],original_final=baseline["final"],
                termination=status,first_end_ticks=first,poses=readings,commands=commands,
                final=prior.mid.leg.observe(plant,(q,v),target),clearance=clearance,min_travel_margin_rad=travel,
                clipped_updates=sum(r["clipped"] for r in commands),integral_cap_updates=sum(r["at_integral_cap"] for r in commands),
                min_torque_headroom_nm=10.-max(max(abs(np.array(r["requested_nm"]))) for r in commands))


def study():
    with ProcessPoolExecutor(max_workers=2) as pool:
        cases=dict(zip(("2mm","3mm"),pool.map(run,(2,3)),strict=True))
    return fb.bc.seal(dict(schema="daedalus.bc_integral_gain.v1",source_sha256=extension.SOURCE_SHA,
        original_ki_s3=48.,ki_s3=KI,kp_s2=fb.KP,kd_s=fb.KD,cap_rad_s2=prior.CAP,controller_hz=48,
        plant_hz=192,budget_ticks=72,cases=cases,scope="Single illustrative one-third increase in integral gain, "
        "chosen before the two replays. Same arrival states, zero initial accumulation, 2.5 mm controller, "
        "250 g load, cap, feedback, torque limits and motion dwell rule. Report first motion-only confirmation "
        "and simultaneous 13-pose/12-command window. Command residual is diagnostic, not a sensor reading. "
        "No gain sweep, second leg or hardware model."))


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
