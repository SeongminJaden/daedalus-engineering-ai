"""Blind static wall selection at the observed integral-release poses."""
from concurrent.futures import ProcessPoolExecutor
from functools import partial
from itertools import product
import json
import numpy as np
from core.assembly import gravity_vector, joint_torques, position_jacobian
from . import embodiment_behavior_clone_integral_extension as extension
from . import embodiment_behavior_clone_ambiguity as ambiguity

fb,access = extension.fb,extension.access
SOURCE = "embodiment-behavior-clone-integral-extension-v1.json"
SOURCE_SHA = "5e49c718aa6b2be7b27b895efdc7d3475e176e0f08c1cb1e306e5ff94680df81"


def run(wall):
    source=fb.dynamics.load(SOURCE,SOURCE_SHA)
    case=source["cases"][f"{wall}mm"]
    parent=fb.dynamics.load(extension.SOURCE,source["source_sha256"])
    midpoint=fb.dynamics.load(extension.prior.SOURCE,parent["source_sha256"])
    leg=fb.dynamics.load(extension.prior.mid.SOURCE,midpoint["source_sha256"])
    plan=fb.dynamics.load(extension.prior.mid.leg.SOURCE,leg["source_sha256"])
    sensor=fb.dynamics.load(*ambiguity.preflight.tare.calibration.SOURCES["sensors"])
    reference=sensor["per_reading_noise_bound_nm"]
    names=["j2_shoulder","j3_elbow"]
    offsets=np.array([sensor["synthetic_offsets_nm"][n] for n in names])
    original=access.loaded.model.source.matched.inputs()[-2]
    arms={w:access.tare.beam.section_arm(original,(50,70,w)) for w in (2,3)}
    plant=arms[wall]
    ctrl=access.tare.beam.section_arm(original,(50,70,2.5))
    if (not case["dwell"]["ever_qualified"] or fb.bc._digest(plant.model_dump(mode="json"))!=case["plant_sha256"]
        or fb.bc._digest(ctrl.model_dump(mode="json"))!=case["controller_sha256"]):
        raise ValueError("Unverified release or arm")
    axes=[next(i for i,j in enumerate(original.actuated_joints()) if j.name==n) for n in names]
    poses=[plan["poses"]["0"]["q_rad"],case["final"]["q_rad"]]
    rho=access.loaded.model.source.DENSITY
    g=gravity_vector()
    tare={w:np.array([joint_torques(a,q,rho)[axes] for q in poses]) for w,a in arms.items()}
    s=np.array([(-position_jacobian(original,q).T@g)[axes] for q in poses])
    readings=np.array([joint_torques(plant,q,rho,tip_force_n=.25*g)[axes]+offsets for q in poses])
    resolution,_,_=ambiguity.certificate(readings,tare[5-wall],s)
    corners=[]
    for signs in product((-1,1),repeat=4):
        sample=readings+reference*np.reshape(signs,(2,2))
        corners.append(ambiguity.preflight.select(sample,tare,s,reference))
    # Reconstruct the actuator inputs at their issuing states from the first timeout.
    q,v=(np.array(case["initial_state"][k]) for k in ("q_rad","v_rad_s"))
    acc=np.array(case["initial_integral_accel_rad_s2"])
    target=np.array(midpoint["target_q_rad"])
    delta=access.loaded.model.yaw_delta(ctrl.link("base_column"),rho)
    solve=partial(access.loaded.payload.acceleration,delta=delta,payload_kg=.25)
    residuals=[]
    for i,update in enumerate(case["updates"]):
        err=target-q
        acc=extension.prior.integral_update(acc,err)
        requested=access.loaded.payload.torque(ctrl,q,v,fb.KP*err-fb.KD*v+acc,None,delta=delta,payload_kg=.25)
        applied=np.clip(requested,-10,10)
        if acc.tolist()!=update["integral_accel_rad_s2"] or 10.-max(abs(requested))!=update["headroom_nm"]:
            raise ValueError("Archived integral/torque replay differs")
        if i>=len(case["updates"])-12:
            static=joint_torques(plant,q,rho,tip_force_n=.25*g)
            residuals.append(dict(tick=update["tick"],q_rad=q.tolist(),applied_nm=applied[axes].tolist(),
                static_nm=static[axes].tolist(),residual_nm=(applied-static)[axes].tolist()))
        for _ in range(4):
            q,v=fb.midpoint_step(plant,q,v,applied,1/192,plant_acceleration=solve)
    if q.tolist()!=case["final"]["q_rad"] or v.tolist()!=case["final"]["v_rad_s"]:
        raise ValueError("Changed observed release state")
    peak=np.max(np.abs([r["residual_nm"] for r in residuals]),axis=0)
    return dict(actual_pose_pair_q_rad=poses,kinematic_eligible=True,synthetic_center_readings_nm=readings.tolist(),
        static_selection=ambiguity.preflight.select(readings,tare,s,reference),corner_decisions=corners,
        first_ambiguity_bound_nm=float(resolution),command_window=residuals,peak_command_residual_nm=peak.tolist(),
        command_window_within_reference=bool(np.all(peak<=reference)),sensor_readings=None)


def study():
    with ProcessPoolExecutor(max_workers=2) as pool:
        cases=dict(zip(("2mm","3mm"),pool.map(run,(2,3)),strict=True))
    return fb.bc.seal(dict(schema="daedalus.bc_release_selection.v1",source_sha256=SOURCE_SHA,
        sensor_model_sha256=ambiguity.preflight.tare.calibration.SOURCES["sensors"][1],channels=["j2_shoulder","j3_elbow"],
        per_reading_bound_nm=.001,cases=cases,scope="Static readings are generated at the common initial and actual "
        "release postures with synthetic constant channel offsets and bounded independent perturbations. The selector "
        "receives only readings, geometric sensitivities and both candidate tare tables. The true plant is used for "
        "signal generation and independent command diagnostics. A command residual within the reference is consistency "
        "evidence only. No sensor readings, contact model or hardware accuracy validation."))


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
