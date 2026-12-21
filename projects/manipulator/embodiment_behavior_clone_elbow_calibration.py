"""Worst-case static torque errors with independent shoulder and elbow sensor offsets."""
import json
import numpy as np

from core.assembly import gravity_vector, joint_torques, position_jacobian
from . import embodiment_behavior_clone_payload_calibration as payload

SOURCE="embodiment-behavior-clone-payload-calibration-v1.json"
SOURCE_SHA="3ccb70aa700e2c4490ef245d0ed6d83cb7d4a39a07e2347e23435f86f0211b6e"
NOISE_NM=.001
ELBOW_BIAS_NM=-.03


def regression(matrix):
    x=np.asarray(matrix,dtype=float)
    if x.ndim!=2 or not np.isfinite(x).all():
        raise ValueError("Expected finite calibration matrix")
    rank=int(np.linalg.matrix_rank(x))
    return rank,np.linalg.pinv(x) if rank==x.shape[1] else None


def assess(axes, offsets, selected, reserved, geometry, applied, joint_names):
    labels=["forearm_mass_kg","tcp_mass_kg"]+[joint_names[a]+"_bias_nm" for a in axes]
    rows=[]
    readings=[]
    for pose in selected:
        background,sensitivity=geometry[pose]
        for i,axis in enumerate(axes):
            rows.append([*sensitivity[axis],*np.eye(len(axes))[i]])
            readings.append(applied[pose][axis]+offsets[i]-background[axis])
    x=np.array(rows)
    rank,pinv=regression(x)
    if pinv is None:
        return dict(status="unobservable",rank=rank)
    estimate=pinv@readings
    validation=[]
    for pose in reserved:
        bg,s=geometry[pose]
        noiseless=bg+s@estimate[:2]-applied[pose]
        transfer=s@pinv[:2]
        spread=NOISE_NM*np.sum(abs(transfer),axis=1)
        validation.append(dict(pose_sha256=pose,noiseless_error_nm=noiseless.tolist(),
                               worst_noise_error_by_joint_nm=spread.tolist()))
    limit=max(validation,key=lambda v:max(v["worst_noise_error_by_joint_nm"]))
    axis=int(np.argmax(limit["worst_noise_error_by_joint_nm"]))
    pose=limit["pose_sha256"]
    bg,s=geometry[pose]
    perturbation=NOISE_NM*np.sign(s[axis]@pinv[:2])
    shifted=pinv@(readings+perturbation)
    replay=float(s[axis]@(shifted-estimate)[:2])
    peak=max(limit["worst_noise_error_by_joint_nm"])
    if not np.isclose(replay,peak,atol=1e-13,rtol=1e-12):
        raise ValueError("Signed perturbation does not attain bound")
    return dict(status="identified",rank=rank,condition_number_si=float(np.linalg.cond(x)),parameters=labels,
                estimates=estimate.tolist(),design_matrix=x.tolist(),background_subtracted_readings_nm=readings,
                worst_parameter_errors=(NOISE_NM*np.sum(abs(pinv),axis=1)).tolist(),
                validation=validation,max_physical_noise_error_nm=peak,
                witness=dict(pose_sha256=pose,joint=joint_names[axis],fit_noise_nm=perturbation.tolist(),
                             noisy_estimates=shifted.tolist(),replayed_noise_error_nm=replay))


def study():
    prior=payload.prior
    fb=prior.fb
    parent=fb.dynamics.load(SOURCE,SOURCE_SHA)
    pool=fb.dynamics.load(payload.bias.SOURCE,parent["pose_pool_file_sha256"])
    _,_,_,_,known,plant,key=prior.previous.inputs()
    if key!=parent["plant_sha256"] or parent["split"]!="development":
        raise ValueError("Unexpected plant or split")
    poses={v["pose_sha256"]:v["q_rad"] for v in pool["validation"]}
    poses[pool["fit_pose_sha256"]]=pool["fit_q_rad"]
    chosen=[v["pose_sha256"] for v in parent["fit_poses"]]
    reserved=[v["pose_sha256"] for v in parent["validation"]]
    if set(chosen)&set(reserved) or set(chosen+reserved)!=set(poses):
        raise ValueError("Calibration/validation pose mismatch")
    geometry={}
    applied={}
    for k,q in poses.items():
        bg,f=prior.hold_model(known,q)
        p=-position_jacobian(known,q).T@gravity_vector()
        geometry[k]=bg,np.column_stack([f,p])
        applied[k]=joint_torques(plant,q,prior.DENSITY,tip_force_n=payload.PAYLOAD_KG*gravity_vector())
    names=parent["joint_names"]
    shoulder=names.index("j2_shoulder")
    elbow=names.index("j3_elbow")
    biases=[payload.bias.BIAS_NM,ELBOW_BIAS_NM]
    solo=assess([shoulder],biases[:1],chosen,reserved,geometry,applied,names)
    dual=assess([shoulder,elbow],biases,chosen,reserved,geometry,applied,names)
    if not np.allclose(solo["estimates"],[parent["fit"]["estimate"][k] for k in payload.PARAMETERS],atol=1e-12,rtol=0):
        raise ValueError("Shoulder-only estimate differs from frozen fit")
    return fb.bc.seal(dict(schema="daedalus.bc_elbow_calibration.v1",source_sha256=SOURCE_SHA,split="development",
                           plant_sha256=key,fit_poses=chosen,validation_poses=reserved,joint_names=names,
                           per_reading_noise_bound_nm=NOISE_NM,true_forearm_mass_kg=plant.link("forearm").mass_kg(prior.DENSITY),
                           true_tcp_mass_kg=payload.PAYLOAD_KG,synthetic_offsets_nm=dict(zip([names[shoulder],names[elbow]],biases)),
                           shoulder_only=solo,shoulder_and_elbow=dual,
                           scope="Unweighted linear least squares for two masses and a separate constant offset "
                           "on each observed channel. Calibration readings are ordered by fit pose, then shoulder "
                           "and elbow. Bound is the worst absolute change in one physical joint torque prediction "
                           "relative to the noiseless fit under independent bounded reading perturbations. "
                           "Validation sensor offsets are excluded from physical torques. Same noiseless rigid "
                           "geometry and known TCP and forearm CoMs; no hardware or drift assessment."))


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
