"""Compare static signatures at observed postures and the last applied hold command."""
from concurrent.futures import ProcessPoolExecutor
import json
import numpy as np
from core.assembly import gravity_vector, joint_torques, position_jacobian
from . import embodiment_behavior_clone_calibration_leg as leg

fb, access = leg.fb, leg.access
SOURCE = "embodiment-behavior-clone-calibration-leg-v1.json"
SOURCE_SHA = "1c9b6cf7f517e5a87de1eaf8da8d30b88bbe8e6a6de91d8f2767cbed0feb1e10"


def run(mode):
    src=fb.dynamics.load(SOURCE,SOURCE_SHA)
    pair=fb.dynamics.load(leg.SOURCE,src["source_sha256"])
    catalog=fb.dynamics.load(leg.previous.thin.SOURCE,pair["source_sha256"])
    _,_,design,_,_,original,_=access.loaded.model.source.matched.inputs()
    arms={2:access.geometry(original,catalog["sections"]),3:original}
    arm=arms[2]
    ctrl=arms[2 if mode=="matched" else 3]
    density=access.loaded.model.source.DENSITY
    delta=access.loaded.model.yaw_delta(arm.link("base_column"),density)
    archived=src["cases"][mode]
    target=np.array(src["target_q_rad"])
    zero=np.zeros(arm.dof)
    state=tuple(np.array(archived["arrival"][k]) for k in ("q_rad","v_rad_s"))
    stand=np.array(design["policies"]["learned"]["knots"][0]["q_rad"])
    # First call of each 8 RHS evaluations (2 explicit midpoint stages x 4 steps)
    # observes the issuing state and clipped torque, before this control interval.
    calls=0
    site={}
    def solve(plant,q,v,tau,rho):
        nonlocal calls
        if calls%8==0:
            site.update(tick=calls//8,q_rad=q.tolist(),v_rad_s=v.tolist(),applied_nm=tau.tolist())
        calls+=1
        return access.loaded.payload.acceleration(plant,q,v,tau,rho,delta=delta,payload_kg=.25)
    last,hold=access.loaded.simulate(arm,state,[(target,zero,zero)]*73,delta,solve,stand,hold=True,
                                    controller_arm=ctrl,controller_payload_kg=.25)
    if hold!=archived["hold"] or calls!=8*(len(hold["trace"])-1) or any(
        a.tolist()!=archived["final"][k] for a,k in zip(last,("q_rad","v_rad_s"))):
        raise ValueError("Hold replay or command clock differs")
    axes=[next(i for i,j in enumerate(arm.actuated_joints()) if j.name==name) for name in ("j2_shoulder","j3_elbow")]
    qpair=[np.array(pair["poses"]["0"]["q_rad"]),last[0]]
    g=gravity_vector()
    sensitivities=[(-position_jacobian(arm,q).T@g)[axes] for q in qpair]
    tare={w:np.array([joint_torques(a,q,density)[axes] for q in qpair]) for w,a in arms.items()}
    bounds={}
    for w,a in arms.items():
        measured=np.array([joint_torques(a,q,density,tip_force_n=.25*g)[axes] for q in qpair])
        threshold,alt_mass,_=leg.previous.ambiguity.certificate(measured,tare[5-w],sensitivities)
        bounds[str(w)]=dict(minimum_ambiguous_nm=float(threshold),alternate_mass_kg=float(alt_mass))
    q,v=np.array(site["q_rad"]),np.array(site["v_rad_s"])
    static=joint_torques(arm,q,density,tip_force_n=.25*g)
    applied=np.array(site["applied_nm"])
    request=access.loaded.payload.torque(ctrl,q,v,fb.KP*(target-q)-fb.KD*v,None,delta=delta,payload_kg=.25)
    if not np.array_equal(np.clip(request,-10,10),applied):
        raise ValueError("Measured plant input differs from reconstructed controller output")
    site.update(requested_nm=request.tolist(),plant_static_at_issue_nm=static.tolist(),
                applied_minus_static_nm=(applied-static).tolist(),channel_difference_nm=(applied-static)[axes].tolist())
    return dict(eligible=archived["verification"]["eligible"],hold_status=hold["termination"],
                final_tick=hold["trace"][-1]["tick"],actual_pose_pair_q_rad=[q.tolist() for q in qpair],
                actual_static_thresholds=bounds,terminal_static_plant_nm=joint_torques(arm,last[0],density,tip_force_n=.25*g).tolist(),
                last_issued=site,static_sensor_reading=None)


def study():
    src=fb.dynamics.load(SOURCE,SOURCE_SHA)
    pair=fb.dynamics.load(leg.SOURCE,src["source_sha256"])
    with ProcessPoolExecutor(max_workers=2) as pool:
        cases=dict(zip(("matched","stale"),pool.map(run,("matched","stale")),strict=True))
    return fb.bc.seal(dict(schema="daedalus.bc_calibration_signal.v1",source_sha256=SOURCE_SHA,
        planned_ambiguity_nm=pair["ranked_pairs"][0]["worst_ambiguity_nm"],registered_sensor_error_nm=pair["registered_error_nm"],
        channels=["j2_shoulder","j3_elbow"],cases=cases,scope="Static identifiability uses the original start and each "
        "actual final posture, hypothetically at rest. Last applied torque is retained from the preceding "
        "control interval and compared to true static gravity at its own issuing pose. Terminal static gravity "
        "is reported separately. Controller output is an actuation command; no sensor readings collected. "
        "A passed position/speed dwell alone cannot establish torque sensor accuracy."))


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
