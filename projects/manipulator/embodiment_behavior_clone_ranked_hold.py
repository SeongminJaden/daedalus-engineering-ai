"""Bounded integral feedback at the first ranked stop from recorded arrivals."""
from concurrent.futures import ProcessPoolExecutor
from functools import partial
import json

import numpy as np
from core.assembly import joint_torques, gravity_vector
from . import embodiment_behavior_clone_ranked_stop as stop
from . import embodiment_behavior_clone_combined_hold as combined

SOURCE = ("embodiment-behavior-clone-ranked-stop-v1.json",
          "53bcc3cff873146b046994d5db78ff5f11c2afc1577f5781a506e17611d7fd29")
fb, access = stop.mid.fb, stop.mid.access


def run(wall, *, wrist_cap=stop.history.CAP):
    src = fb.dynamics.load(*SOURCE)
    old = src["cases"][f"{wall}mm"]
    _,_,design,_,_,original,_ = access.loaded.model.source.matched.inputs()
    ctrl,plant = [access.tare.beam.section_arm(original,(50,70,w)) for w in (2.5,wall)]
    for arm,key in ((ctrl,"controller_sha256"),(plant,"plant_sha256")):
        if fb.bc._digest(arm.model_dump(mode="json")) != old[key]:
            raise ValueError("Arm geometry changed")
    target = np.array(src["target_q_rad"])
    q,v = [np.array(old["arrival"][k]) for k in ("q_rad","v_rad_s")]
    if old["motion"]["termination"] != "complete" or old["release_eligible"]:
        raise ValueError("Expected a completed leg and failed prior hold")
    density = access.loaded.model.source.DENSITY
    delta = access.loaded.model.yaw_delta(ctrl.link("base_column"),density)
    solve = partial(access.loaded.payload.acceleration,delta=delta,payload_kg=.25)
    feedback = np.zeros_like(q)
    poses,commands = [],[]
    joints = plant.actuated_joints()
    caps = np.array([wrist_cap if j.name == "j5_wrist_pitch" else stop.history.CAP for j in joints])
    if not np.isfinite(caps).all() or np.any(caps <= 0):
        raise ValueError("Integral caps must be positive and finite")
    lo = np.array([j.lower_limit for j in joints])
    hi = np.array([j.upper_limit for j in joints])
    min_travel = float(np.min(np.minimum(q-lo,hi-q)))
    failure = None
    for tick in range(73):
        obs = stop.mid.leg.observe(plant,(q,v),target)
        poses.append(dict(tick=tick,**obs))
        if tick==72:
            break
        feedback = np.clip(feedback+stop.history.KI*(target-q)/fb.HZ,-caps,caps)
        acceleration = fb.KP*(target-q)-fb.KD*v+feedback
        request = access.loaded.payload.torque(ctrl,q,v,acceleration,None,delta=delta,payload_kg=.25)
        applied = np.clip(request,-10,10)
        static = joint_torques(plant,q,density,tip_force_n=.25*gravity_vector())
        commands.append(dict(tick=tick,integral_rad_s2=feedback.tolist(),requested_nm=request.tolist(),
            applied_nm=applied.tolist(),static_nm=static.tolist(),channel_residual_nm=(applied-static)[1:3].tolist()))
        for substep in range(4):
            q,v=fb.midpoint_step(plant,q,v,applied,1/192,plant_acceleration=solve)
            if not np.isfinite([q,v]).all():
                raise ValueError("Nonfinite integration state")
            min_travel=min(min_travel,float(np.min(np.minimum(q-lo,hi-q))))
            if min_travel<0:
                failure=dict(tick=tick,substep=substep+1)
                break
        if failure:
            break
    first = combined.windows(poses,commands[:len(poses)-1],.001)
    stand=np.array(design["policies"]["learned"]["knots"][0]["q_rad"])
    clearance=access.loaded.settle.replay.clearance.compare(plant,stand,[np.array(p["q_rad"]) for p in poses],
                                                          [target]*len(poses),failure is None)
    return dict(arrival=old["arrival"],prior_hold_status=old["hold"]["termination"],failure=failure,
        poses=poses,commands=commands,first_end_ticks=first,clearance=clearance,
        min_joint_travel_margin_rad=min_travel,min_torque_headroom_nm=10-max(np.max(np.abs(c["requested_nm"])) for c in commands),
        clipped_updates=sum(c["requested_nm"]!=c["applied_nm"] for c in commands),
        integral_cap_updates=sum(np.any(np.abs(c["integral_rad_s2"])==caps) for c in commands).item(),
        last_state=access.bracket.snapshot((q,v)),sensor_readings=None)


def study():
    with ProcessPoolExecutor(max_workers=2) as pool:
        cases=dict(zip(("2mm","3mm"),pool.map(run,(2,3)),strict=True))
    return fb.bc.seal(dict(schema="daedalus.bc_ranked_hold.v1",source_sha256=SOURCE[1],cases=cases,
        plant_hz=192,controller_hz=48,hold_budget_ticks=72,window_ticks=12,position_limit_m=.0005,
        speed_limit_m_s=.001,channel_residual_limit_nm=.001,channels=["j2_shoulder","j3_elbow"],
        ki_s3=stop.history.KI,integral_acceleration_cap_rad_s2=stop.history.CAP,payload_kg=.25,
        scope="Motion and commands cover the original deadline independent of early diagnostic eligibility. "
              "Integrator starts at zero on arrival. Shoulder and elbow command residuals compare clipped "
              "commands with actual-plant static torque at the issuing pose. No torque sensor, second leg "
              "or uncertain payload simulation. Clearance uses sampled outer boxes."))


if __name__ == "__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
