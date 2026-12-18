"""Propagate forearm gravity bending to the tool origin on frozen nominal development knots."""
import json
import numpy as np
from scipy.spatial.transform import Rotation

from core.assembly import forward_kinematics, gravity_vector
from core.materials import get_material
from .embodiment_fixture_gravity import DENSITY, DEVELOPMENT_IDS, IK_SHA256, MANIFEST_SHA256, ROOT, frozen_arms, load_paths
from .embodiment_fixture_integral_stations import frozen
from .payload_bending import _cantilever

GRAVITY_SHA256 = "275733e5cfeeef181c7b7559891af2b17255359c4f4e93db8585984f4e1e923f"


def propagate(end, tool, bend, rotation):
    """Inputs are nominal base-frame transforms and local end displacement/rotation."""
    distal = np.linalg.solve(end,tool)
    lever = distal[:3,3]
    relative = np.eye(4)
    relative[:3,:3] = Rotation.from_rotvec(rotation).as_matrix()
    relative[:3,3] = bend
    moved = end @ relative @ distal
    finite = moved[:3,3]-tool[:3,3]
    direct = end[:3,:3] @ bend
    turned = end[:3,:3] @ np.cross(rotation,lever)
    linear = direct+turned
    error = float(np.linalg.norm(finite-linear))
    # Taylor's integral remainder for a rotation about a fixed unit axis, plus transform roundoff.
    bound = .5*np.linalg.norm(lever)*np.dot(rotation,rotation)
    guard = 128*np.finfo(float).eps*(1.+np.linalg.norm(end[:3,3])+np.linalg.norm(tool[:3,3])+np.linalg.norm(lever))
    if not np.isfinite(error) or error > bound+guard:
        raise ValueError("Rigid transform and first-order prediction differ beyond the rotation remainder")
    return dict(end_to_tool_local_m=lever.tolist(),end_translation_base_m=direct.tolist(),
                end_rotation_local_rad=np.asarray(rotation).tolist(),end_rotation_rad=float(np.linalg.norm(rotation)),
                rotation_contribution_base_m=turned.tolist(),linear_tool_displacement_base_m=linear.tolist(),
                linear_tool_displacement_m=float(np.linalg.norm(linear)),finite_tool_displacement_base_m=finite.tolist(),
                linear_vs_finite_error_m=error,remainder_bound_m=float(bound),numerical_guard_m=float(guard))


def sample(arm,q,load):
    link=arm.link("forearm")
    pose=forward_kinematics(arm,q)
    frame=pose.link_transforms[link.name]
    length=np.array([link.length_m,0.,0.])
    own=link.mass_kg(DENSITY)*(frame[:3,:3].T@gravity_vector())
    distal_force=load["root_force_local_n"]-own
    distal_moment=(np.subtract(load["root_moment_local_nm"],load["forearm_self_moment_nm"])
                   -np.cross(length,distal_force))
    _,bend,rotation=_cantilever(link,distal_force,distal_moment,own,get_material(link.genome.material_id).axial_modulus_pa())
    if not np.allclose(bend,load["tip_transverse_deflection_local_m"],rtol=1e-12,atol=1e-18):
        raise ValueError("Forearm bending differs from frozen gravity calculation")
    end=frame.copy()
    end[:3,3]+=frame[:3,:3]@length
    return propagate(end,pose.tool,bend,rotation)


def study():
    gravity=frozen("embodiment-fixture-gravity-v1.json",GRAVITY_SHA256)
    ik=load_paths((ROOT/"embodiment-fixture-ik-v1.json").read_bytes())
    if gravity["split"]!="development" or gravity["ik_sha256"]!=IK_SHA256 or gravity["manifest_sha256"]!=MANIFEST_SHA256:
        raise ValueError("Expected frozen development gravity data")
    paths={t["task_id"]:t for t in ik["tasks"]}
    arms={r:(c["design_sha256"],arm) for r,c,arm in frozen_arms()}
    cases=[]
    for case in gravity["cases"]:
        role,task=case["role"],case["task_id"]
        if task not in DEVELOPMENT_IDS or case["task_sha256"]!=paths[task]["task_sha256"]:
            raise ValueError("Development task identity mismatch")
        design=next(d for d in paths[task]["designs"] if d["role"]==role)
        sha,arm=arms[role]
        if not sha==design["design_sha256"]==case["design_sha256"]:
            raise ValueError("Forearm design identity mismatch")
        rows=[]
        for point,load in zip(design["waypoints"],case["knots"],strict=True):
            if (point["index"],point["solved"])!=(load["index"],load["solved"]):
                raise ValueError("Frozen IK and gravity knot mismatch")
            row=dict(index=point["index"],solved=point["solved"])
            if point["solved"]:
                row.update(sample(arm,point["q_rad"],load))
            rows.append(row)
        cases.append(dict(task_id=task,task_sha256=case["task_sha256"],role=role,design_sha256=sha,
                          payload_kg=case["payload_kg"],knots=rows))
    return dict(schema="daedalus.fixture_tcp.v1",split="development",gravity_sha256=GRAVITY_SHA256,
                ik_sha256=IK_SHA256,manifest_sha256=MANIFEST_SHA256,cases=cases,
                scope="Static gravity bending of the forearm only, at nominal IK knots. Downstream links move "
                      "rigidly with its distal section. Finite rotation checks kinematic propagation only.")


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
