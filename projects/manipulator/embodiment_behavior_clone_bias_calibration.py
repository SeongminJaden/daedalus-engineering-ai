"""Separate forearm mass and a constant shoulder sensor offset using two holds."""
import json
import math

from core.assembly import joint_torques
from . import embodiment_behavior_clone_mass_calibration as prior

SOURCE="embodiment-behavior-clone-mass-calibration-v1.json"
SOURCE_SHA="01b6c6eda270675e8e6cb356cb541089d8d4de6c1144f311d87124a2796ad7ae"
BIAS_NM=.05


def choose_second(first_sensitivity, candidates):
    """Use only precomputed kinematic gravity sensitivities and pose IDs."""
    return min(candidates,key=lambda key:(-abs(candidates[key]-first_sensitivity),key))


def fit(s0,s1,y0,y1):
    """y is measured shoulder torque minus the known background torque."""
    if not all(map(math.isfinite,(s0,s1,y0,y1))):
        raise ValueError("Nonfinite two-pose input")
    delta=s1-s0
    if abs(delta)<=prior.SENSITIVITY_FLOOR:
        return dict(status="unobservable",mass_kg=None,bias_nm=None)
    mass=(y1-y0)/delta
    if mass<0:
        return dict(status="inconsistent_negative_mass",mass_kg=None,bias_nm=None)
    return dict(status="identified", mass_kg=mass,bias_nm=y0-s0*mass,
                mass_error_gain_kg_per_nm=2/abs(delta),
                bias_error_gain_nm_per_nm=(abs(s0)+abs(s1))/abs(delta))


def study():
    fb=prior.fb
    parent=fb.dynamics.load(SOURCE,SOURCE_SHA)
    _,_,pair,_,known,plant,plant_id=prior.previous.inputs()
    if parent["split"]!="development" or parent["design_sha256"]!=plant_id or parent["fit_pair_id"]!=pair["pair_id"]:
        raise ValueError("Changed calibration registration")
    axis=parent["joint_names"].index("j2_shoulder")
    poses={r["pose_sha256"]:r["q_rad"] for r in parent["validation"]}
    first=parent["fit_pose_sha256"]
    poses[first]=parent["fit_q_rad"]
    geometry={k:prior.hold_model(known,q) for k,q in poses.items()}
    s0=float(geometry[first][1][axis])
    options={k:float(s[axis]) for k,(_,s) in geometry.items() if k!=first}
    second=choose_second(s0,options)
    # Synthesize sensor readings only after pose selection.
    obs={k:joint_torques(plant,q,prior.DENSITY)[axis]+BIAS_NM for k,q in poses.items()}
    y={k:float(v-geometry[k][0][axis]) for k,v in obs.items()}
    single=prior.infer(obs[first],geometry[first][0][axis],s0)
    single["bias_nm"]=0.
    two=fit(s0,options[second],y[first],y[second])
    true_mass=plant.link("forearm").mass_kg(prior.DENSITY)
    for model in (single,two):
        model["mass_error_kg"]=None if model["mass_kg"] is None else model["mass_kg"]-true_mass
        model["bias_error_nm"]=None if model["bias_nm"] is None else model["bias_nm"]-BIAS_NM
    validation=[]
    for k,q in poses.items():
        if k in (first,second):
            continue
        background,s=geometry[k]
        actual=joint_torques(plant,q,prior.DENSITY)
        models={}
        for label,model in (("one_hold_zero_bias",single),("two_hold",two)):
            if model["mass_kg"] is None:
                models[label]=None
                continue
            physical=background+s*model["mass_kg"]
            models[label]=dict(physical_torque_errors_nm=(physical-actual).tolist(),
                shoulder_sensor_error_nm=float(physical[axis]+model["bias_nm"]-obs[k]))
        validation.append(dict(pose_sha256=k,observed_shoulder_nm=float(obs[k]),models=models))
    return fb.bc.seal(dict(schema="daedalus.bc_two_hold.v1",source_sha256=SOURCE_SHA,split="development",
        plant_sha256=plant_id,nominal_sha256=parent["nominal_model_sha256"],joint_names=parent["joint_names"],
        selected_joint="j2_shoulder",mass_truth_kg=true_mass,synthetic_sensor_offset_nm=BIAS_NM,
        first_pose=first,first_task_id=parent["fit_task_id"],second_pose=second,
        second_pose_origins=next(r["origins"] for r in parent["validation"] if r["pose_sha256"]==second),
        fit_measurements=[dict(pose_sha256=k,
        sensitivity_nm_per_kg=float(geometry[k][1][axis]),background_nm=float(geometry[k][0][axis]),
        observation_nm=float(obs[k])) for k in (first,second)],
        candidate_pairs=[dict(second_pose_sha256=k,sensitivity_difference_nm_per_kg=s-s0,
        observable=abs(s-s0)>prior.SENSITIVITY_FLOOR) for k,s in options.items()],
        sensitivity_floor_nm_per_kg=prior.SENSITIVITY_FLOOR,
        repeated_pose_control=fit(s0,s0,y[first],y[first]),one_hold_zero_bias=single,two_hold=two,
        validation=validation,scope="Select the second development pose by maximum absolute difference in "
        "shoulder gravity sensitivity. A one-hold estimate assumes zero offset; arbitrary mass and bias "
        "cannot be separated with one scalar reading. Report signed prediction minus observation or truth. "
        "Error gains bound the two parameter errors per unit independent absolute observation error at each "
        "hold. Noiseless static model with known CoM, other links and no payload, bias drift or friction."))


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
