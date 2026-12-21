"""Identify one forearm mass from one synthetic static joint torque."""
import json

import numpy as np
from core.assembly import forward_kinematics, gravity_vector, joint_torques, position_jacobian, transform_point
from . import embodiment_behavior_clone_wall_feedback as previous

fb = previous.fb
DENSITY = 2700.
# Numerical conditioning cutoff for a scalar inversion, in N m/kg.
SENSITIVITY_FLOOR = 1e-9
MATRIX = "embodiment-behavior-clone-model-matrix-v1.json"
MATRIX_SHA = "85357ea5fbf1b4ac7d936ed6c1c6b344ae419652c2cb1fa85b9296239c2d4531"


def hold_model(known, q):
    """Return gravity holding torque = background + mass * sensitivity."""
    forearm = known.link("forearm")
    frame = forward_kinematics(known,q).link_transforms[forearm.name]
    com = transform_point(frame,forearm.com_local())
    jac = position_jacobian(known,q,point_world=com,link_name=forearm.name)
    sensitivity = -(jac.T @ gravity_vector())
    nominal = joint_torques(known,q,DENSITY)
    return nominal - forearm.mass_kg(DENSITY)*sensitivity, sensitivity


def infer(measured, background, sensitivity):
    if not np.isfinite([measured,background,sensitivity]).all():
        raise ValueError("Nonfinite hold calibration input")
    if abs(sensitivity) <= SENSITIVITY_FLOOR:
        return dict(status="unobservable",mass_kg=None)
    mass=float((measured-background)/sensitivity)
    return dict(status="identified" if mass>=0 else "inconsistent_negative_mass",mass_kg=mass if mass>=0 else None)


def study():
    matrix=fb.dynamics.load(MATRIX,MATRIX_SHA)
    _,_,pair,_,known,actual,plant_sha=previous.inputs()
    if matrix["source_pair_id"]!=pair["pair_id"] or matrix["plant_sha256"]!=plant_sha:
        raise ValueError("Changed physical mass calibration assignment")
    src=fb.dynamics.load(fb.dynamics.SOURCE,fb.dynamics.SOURCE_SHA)
    if src["split"]!="development":
        raise ValueError("Expected development trajectories")
    q=pair["policies"]["teacher"]["knots"][0]["q_rad"]
    if pair["policies"]["learned"]["knots"][0]["q_rad"]!=q:
        raise ValueError("Initial poses differ")
    b,s=hold_model(known,q)
    # Select the most sensitive channel solely from geometry, before generating observations.
    index=int(abs(s).argmax())
    obs=joint_torques(actual,q,DENSITY)
    names=[j.name for j in known.actuated_joints()]
    channels=[dict(joint=name,sensitivity_nm_per_kg=float(s[i]),background_nm=float(b[i]),
                   observation_nm=float(obs[i]),**infer(obs[i],b[i],s[i])) for i,name in enumerate(names)]
    estimate=channels[index]["mass_kg"]
    sites={}
    for row in src["pairs"]:
        if row["design_sha256"]!=pair["design_sha256"]:
            continue
        for policy, trial in row["policies"].items():
            for i,k in enumerate(trial["knots"]):
                pose=k["q_rad"]
                pose_id=fb.bc._digest(pose)
                if pose==q:
                    continue
                entry=sites.setdefault(pose_id,dict(pose_sha256=pose_id,q_rad=pose,origins=[]))
                entry["origins"].append(dict(task_id=row["task_id"],policy=policy,knot=i))
    for row in sites.values():
        observed=joint_torques(actual,row["q_rad"],DENSITY)
        background,sensitivity=hold_model(known,row["q_rad"])
        predicted=None if estimate is None else background+estimate*sensitivity
        row.update(observed_nm=observed.tolist(),predicted_nm=None if predicted is None else predicted.tolist(),
                   max_error_nm=None if predicted is None else float(max(abs(predicted-observed))),
                   uncalibrated_max_error_nm=float(max(abs(joint_torques(known,row["q_rad"],DENSITY)-observed))))
    truth=actual.link("forearm").mass_kg(DENSITY)
    return fb.bc.seal(dict(schema="daedalus.bc_mass_calibration.v1",source_sha256=MATRIX_SHA,
        pose_archive_sha256=fb.dynamics.SOURCE_SHA,split="development",design_sha256=plant_sha,
        nominal_model_sha256=pair["design_sha256"],fit_pair_id=pair["pair_id"],fit_task_id=pair["task_id"],
        fit_pose_sha256=fb.bc._digest(q),fit_q_rad=q,selected_joint=names[index],channels=channels,
        mass_kg=estimate,synthetic_truth_kg=truth,nominal_mass_kg=known.link("forearm").mass_kg(DENSITY),
        absolute_mass_error_kg=None if estimate is None else abs(estimate-truth),joint_names=names,
        sensitivity_floor_nm_per_kg=SENSITIVITY_FLOOR,gravity_base_m_s2=gravity_vector().tolist(),
        validation=list(sites.values()),validation_unique_poses=len(sites),
        scope="One noiseless synthetic holding torque from the largest absolute gravity sensitivity at "
        "the original short-arm start. All other joint channels are diagnostics. Known forearm CoM, kinematics "
        "and all other link weights, zero payload, zero acceleration, no friction or sensor bias. "
        "Validation uses distinct poses with the same synthetic gravity model. A single mass does not identify "
        "a full inertia tensor, material, or wall thickness."))


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
