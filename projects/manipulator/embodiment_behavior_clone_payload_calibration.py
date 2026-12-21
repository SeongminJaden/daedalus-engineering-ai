"""Identify forearm and TCP masses plus a constant shoulder-sensor offset."""
from itertools import combinations
import json

import numpy as np
from core.assembly import gravity_vector, joint_torques, position_jacobian
from . import embodiment_behavior_clone_bias_calibration as bias

prior=bias.prior
SOURCE="embodiment-behavior-clone-bias-calibration-v1.json"
SOURCE_SHA="b3d3664dfcf8a9818831e4dfa0f7b5f04796a59b64d73d4f5a6a11c2072b16e2"
PAYLOAD_KG=.25
PARAMETERS=("forearm_kg","payload_kg","offset_nm")


def select_poses(rows):
    """Largest absolute determinant, with a lexicographic tie-break over pose IDs."""
    triples=combinations(sorted(rows),3)
    return min(triples,key=lambda keys:-abs(np.linalg.det([rows[k] for k in keys])))


def solve(rows, corrected_observations):
    x=np.asarray(rows,dtype=float)
    y=np.asarray(corrected_observations,dtype=float)
    if x.shape!=(3,3) or y.shape!=(3,) or not np.isfinite(x).all() or not np.isfinite(y).all():
        raise ValueError("Expected three finite rows and observations")
    rank=int(np.linalg.matrix_rank(x))
    if rank<3:
        return dict(status="unobservable",rank=rank,estimate=None)
    estimate=np.linalg.solve(x,y)
    gains=np.sum(abs(np.linalg.inv(x)),axis=1)
    return dict(status="identified" if min(estimate[:2])>=0 else "inconsistent_negative_mass",rank=rank,
                estimate=dict(zip(PARAMETERS,estimate.tolist())),determinant=float(np.linalg.det(x)),
                condition_number_si=float(np.linalg.cond(x)),
                worst_parameter_error_per_nm=dict(zip(PARAMETERS,gains.tolist())))


def study():
    fb=prior.fb
    parent=fb.dynamics.load(SOURCE,SOURCE_SHA)
    pool=fb.dynamics.load(bias.SOURCE,parent["source_sha256"])
    _,_,_,_,known,plant,plant_sha=prior.previous.inputs()
    if parent["plant_sha256"]!=plant_sha or parent["split"]!="development":
        raise ValueError("Calibration design or split differs")
    axis=pool["joint_names"].index("j2_shoulder")
    poses={r["pose_sha256"]:r["q_rad"] for r in pool["validation"]}
    poses[pool["fit_pose_sha256"]]=pool["fit_q_rad"]
    rows={}
    models={}
    for key,q in poses.items():
        background,forearm=prior.hold_model(known,q)
        payload=-(position_jacobian(known,q).T@gravity_vector())
        models[key]=background,forearm,payload
        rows[key]=[float(forearm[axis]),float(payload[axis]),1.]
    chosen=select_poses(rows)
    # Generate readings after selection. Synthetic observations use the plant statics API.
    torques={k:joint_torques(plant,q,prior.DENSITY,tip_force_n=PAYLOAD_KG*gravity_vector()) for k,q in poses.items()}
    sensor={k:float(t[axis]+bias.BIAS_NM) for k,t in torques.items()}
    x=[rows[k] for k in chosen]
    y=[sensor[k]-models[k][0][axis] for k in chosen]
    fitted=solve(x,y)
    truth=dict(forearm_kg=plant.link("forearm").mass_kg(prior.DENSITY),payload_kg=PAYLOAD_KG,offset_nm=bias.BIAS_NM)
    validation=[]
    for k in sorted(set(poses)-set(chosen)):
        entry=dict(pose_sha256=k,observed_shoulder_nm=sensor[k])
        if fitted["status"]=="identified":
            p=fitted["estimate"]
            background,forearm,payload=models[k]
            predicted=background+p["forearm_kg"]*forearm+p["payload_kg"]*payload
            entry.update(physical_errors_nm=(predicted-torques[k]).tolist(),
                         shoulder_sensor_error_nm=float(predicted[axis]+p["offset_nm"]-sensor[k]))
        validation.append(entry)
    return fb.bc.seal(dict(schema="daedalus.bc_payload_calibration.v1",source_sha256=SOURCE_SHA,
        pose_pool_file_sha256=parent["source_sha256"],split="development",plant_sha256=plant_sha,
        nominal_model_sha256=parent["nominal_sha256"],shoulder_axis=axis,joint_names=pool["joint_names"],
        tcp_mass_point_tool_m=[0.,0.,0.],candidate_triples=sum(1 for _ in combinations(poses,3)),
        fit_poses=[dict(pose_sha256=k,q_rad=poses[k],row=rows[k],background_nm=float(models[k][0][axis]),
                        shoulder_sensor_nm=sensor[k]) for k in chosen],sensitivity_columns=list(PARAMETERS),
        synthetic_truth=truth,fit=fitted,repeated_pose_control=solve([x[0],x[1],x[1]],[y[0],y[1],y[1]]),
        validation=validation,scope="Three noiseless static shoulder readings. Select a full-rank triple by "
        "maximizing absolute determinant using only pose geometry. First two columns are holding torque "
        "per kg at the forearm CoM and TCP, third is additive sensor offset. The condition number uses "
        "numerical SI coordinates (kg, kg, N·m). Absolute row sums of the inverse bound parameter error per "
        "unit independent bounded sensor error. Known load points and all other link weights; no drift, "
        "contact, motion or physical calibration."))


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
