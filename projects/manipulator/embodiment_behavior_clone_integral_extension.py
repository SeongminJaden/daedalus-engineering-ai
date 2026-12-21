"""Continue a fixed midpoint controller from the first integral-hold timeout."""
from concurrent.futures import ProcessPoolExecutor
from functools import partial
import json
import numpy as np
from core.assembly import forward_kinematics
from . import embodiment_behavior_clone_midwall_integral as prior

fb,access = prior.fb,prior.access
SOURCE = "embodiment-behavior-clone-midwall-integral-v1.json"
SOURCE_SHA = "70df13ed5292e93ec95ac58cd922e2f20b50dac75c75894ecd8ca94c09367456"


def run(wall):
    src=fb.dynamics.load(SOURCE,SOURCE_SHA)
    case=src["cases"][f"{wall}mm"]
    ref=fb.dynamics.load(prior.SOURCE,src["source_sha256"])
    target=np.array(ref["target_q_rad"])
    _,_,design,_,_,original,_=access.loaded.model.source.matched.inputs()
    controller=access.tare.beam.section_arm(original,(50,70,2.5))
    plant=access.tare.beam.section_arm(original,(50,70,wall))
    if (case["termination"]!="budget_exhausted" or case["dwell"]["ever_qualified"] or len(case["updates"])!=72 or
        fb.bc._digest(controller.model_dump(mode="json"))!=case["controller_sha256"] or
        fb.bc._digest(plant.model_dump(mode="json"))!=case["plant_sha256"]):
        raise ValueError("Unverified controller, plant or timeout")
    q,v=(np.array(case["final"][k]) for k in ("q_rad","v_rad_s"))
    acc=np.array(case["updates"][-1]["integral_accel_rad_s2"])
    stand=np.array(design["policies"]["learned"]["knots"][0]["q_rad"])
    density=access.loaded.model.source.DENSITY
    delta=access.loaded.model.yaw_delta(controller.link("base_column"),density)
    solve=partial(access.loaded.payload.acceleration,delta=delta,payload_kg=.25)
    lo,hi=np.array([(j.lower_limit,j.upper_limit) for j in plant.actuated_joints()]).T
    goal=forward_kinematics(plant,target).tool_position()
    direction=forward_kinematics(plant,q).tool_position()-goal
    direction=direction/np.linalg.norm(direction)
    poses,trace,updates=[],[],[]
    travel=float(min(np.minimum(q-lo,hi-q)))
    status="budget_exhausted"
    history=case["trace"][:-1]
    for tick in range(72,145):
        poses.append(q.copy())
        obs=prior.mid.leg.observe(plant,(q,v),target)
        error_xyz=np.array(obs["actual_base_tool_transform"])[:3,3]-goal
        trace.append(dict(tick=tick,position_norm_m=obs["position_error_m"],speed_m_s=obs["tcp_speed_m_s"],
                          signed_projection_m=float(direction@error_xyz)))
        if access.loaded.settle.rule.dwell(history+trace)["ever_qualified"]:
            status="confirmed"
            break
        if tick==144:
            break
        error=target-q
        acc=prior.integral_update(acc,error)
        requested=access.loaded.payload.torque(controller,q,v,fb.KP*error-fb.KD*v+acc,None,delta=delta,payload_kg=.25)
        applied=np.clip(requested,-10,10)
        updates.append(dict(tick=tick,integral_accel_rad_s2=acc.tolist(),headroom_nm=10.-float(max(abs(requested))),
                            clipped=bool(np.any(requested!=applied)),integral_at_cap=bool(np.any(abs(acc)==prior.CAP))))
        for sub in range(4):
            q,v=fb.midpoint_step(plant,q,v,applied,1/192,plant_acceleration=solve)
            if not np.isfinite([q,v]).all():
                raise ValueError("Nonfinite state")
            travel=min(travel,float(min(np.minimum(q-lo,hi-q))))
            if travel<0:
                status="joint_travel"
                break
        if status=="joint_travel":
            break
    if any(trace[0][k]!=case["trace"][-1][k] for k in case["trace"][-1]):
        raise ValueError("Discontinuous extension boundary")
    witness=min(trace,key=lambda r:r["signed_projection_m"])
    crossing=next((r["tick"] for r in trace if r["signed_projection_m"]<0),None)
    return dict(controller_sha256=case["controller_sha256"],plant_sha256=case["plant_sha256"],
                original_termination=case["termination"],initial_state=case["final"],
                initial_integral_accel_rad_s2=case["updates"][-1]["integral_accel_rad_s2"],
                termination=status,additional_ticks=len(updates),additional_time_s=len(updates)/48,
                dwell=access.loaded.settle.rule.dwell(history+trace),trace=trace,updates=updates,
                final=prior.mid.leg.observe(plant,(q,v),target),final_integral_accel_rad_s2=acc.tolist(),
                first_crossing_tick=crossing,peak_projected_overshoot_m=max(0.,-witness["signed_projection_m"]),
                peak_overshoot_tick=witness["tick"] if crossing is not None else None,
                min_joint_travel_margin_rad=travel,min_torque_headroom_nm=min(u["headroom_nm"] for u in updates),
                clearance=access.loaded.settle.replay.clearance.compare(plant,stand,poses,[target]*len(poses),status!="joint_travel"))


def study():
    with ProcessPoolExecutor(max_workers=2) as pool:
        cases=dict(zip(("2mm","3mm"),pool.map(run,(2,3)),strict=True))
    return fb.bc.seal(dict(schema="daedalus.bc_integral_extension.v1",source_sha256=SOURCE_SHA,cases=cases,
        additional_budget_ticks=72,controller_hz=48,plant_hz=192,scope="Frozen integral gain and cap, 2.5 mm controller "
        "and 250 g point load. Positive overshoot measures how far the sampled TCP passed the target plane normal "
        "to its tick-72 error vector, through release or timeout. This projection excludes lateral deviation. "
        "Dwell reuses full position/speed history. Clearance sampled at 48 Hz. No hardware or torque sensing."))


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
