"""Static gravity wrench and forearm bending at the frozen development IK knots."""
import json

import numpy as np
from scipy.spatial.transform import Rotation

from core.assembly import forward_kinematics, gravity_vector, joint_torques, position_jacobian, transform_point
from core.materials import get_material
from .embodiment_fixture_ik import DEVELOPMENT_IDS, MANIFEST_SHA256, ROOT, frozen_arms, load_spec
from .embodiment_fixture_load import IK_SHA256, load_paths
from .payload_bending import _cantilever

DENSITY = 2700.  # Match the frozen dynamics model, including for link self-weight.
CHECK_ATOL_NM = 1e-10


def virtual_moment(offsets, forces):
    """Independent gravity virtual work about three local axes. U(angle) contains one harmonic."""
    moments=[]
    for axis in np.eye(3):
        quarter_turn=Rotation.from_rotvec(axis*np.pi/2)
        plus=-np.sum(quarter_turn.apply(offsets)*forces)
        minus=-np.sum(quarter_turn.inv().apply(offsets)*forces)
        moments.append((minus-plus)/2)  # applied moment = -U'(0)
    return np.array(moments)


def knot(arm,q,payload_kg,payload_com):
    joints=arm.ordered_joints()
    forearm=arm.link("forearm")
    index=next(i for i,j in enumerate(joints) if j.child==forearm.name)
    elbow=joints[index]
    pose=forward_kinematics(arm,q)
    frame=pose.link_transforms[forearm.name]
    root=frame[:3,3]
    rot=frame[:3,:3]
    gravity=gravity_vector()
    support={}
    masses=[]
    points=[]
    for joint in joints[index:]:
        link=arm.link(joint.child)
        masses.append(link.mass_kg(DENSITY))
        points.append(transform_point(pose.link_transforms[link.name],link.com_local()))
    payload_point=transform_point(pose.tool,payload_com)
    points.append(payload_point)
    masses.append(payload_kg)
    offsets=(np.asarray(points)-root)@rot
    forces=np.asarray(masses)[:,None]*(rot.T@gravity)
    moments=np.cross(offsets,forces)
    moment=moments.sum(axis=0)
    force=forces.sum(axis=0)
    potential=virtual_moment(offsets,forces)
    holding=joint_torques(arm,q,DENSITY)-position_jacobian(arm,q,point_world=payload_point).T@(payload_kg*gravity)
    elbow_index=next(i for i,j in enumerate(arm.actuated_joints()) if j.name==elbow.name)
    elbow_holding=float(holding[elbow_index])
    projected=-float(pose.joint_axes[elbow.name]@(rot@moment))
    difference=float(max(np.max(np.abs(moment-potential)),abs(elbow_holding-projected)))
    if difference>CHECK_ATOL_NM or not np.isfinite(difference):
        raise ValueError("Independent gravity moments disagree")
    distal_force=forces[1:].sum(axis=0)
    end_offset=np.array([forearm.length_m,0.,0.])
    end_moment=np.cross(offsets[1:]-end_offset,forces[1:]).sum(axis=0)
    stress,bend,_=_cantilever(forearm,distal_force,end_moment,forces[0],
                              get_material(forearm.genome.material_id).axial_modulus_pa(),root_components=support)
    return dict(root_force_local_n=force.tolist(),root_moment_local_nm=moment.tolist(),
                forearm_self_moment_nm=moments[0].tolist(),downstream_link_moment_nm=moments[1:-1].sum(axis=0).tolist(),
                payload_moment_nm=moments[-1].tolist(),bending_moment_nm=float(np.linalg.norm(moment[1:])),
                virtual_work_moment_nm=potential.tolist(),jacobian_elbow_holding_nm=elbow_holding,
                projected_elbow_holding_nm=projected,verification_error_nm=difference,
                extreme_root_normal_stress_pa=float(stress),minimum_signed_corner_pa=support["root_normal_min_pa"],
                maximum_signed_corner_pa=support["root_normal_max_pa"],tip_transverse_deflection_local_m=bend.tolist(),
                tip_transverse_deflection_m=float(np.linalg.norm(bend)))


def study():
    paths=load_paths((ROOT/"embodiment-fixture-ik-v1.json").read_bytes())
    spec=load_spec((ROOT/"embodiment-task-family-v1.json").read_bytes())
    if paths["manifest_sha256"]!=MANIFEST_SHA256 or paths["split"]!="development" or tuple(t["task_id"] for t in paths["tasks"])!=DEVELOPMENT_IDS:
        raise ValueError("Expected frozen development knots")
    arms={r:(choice["design_sha256"],arm) for r,choice,arm in frozen_arms()}
    com=spec["controller"]["known_payload_center_tool_m"]
    cells=[]
    for path in paths["tasks"]:
        for d in path["designs"]:
            design,arm=arms[d["role"]]
            if design!=d["design_sha256"] or spec["designs"][d["role"]]!=design:
                raise ValueError("Arm identity mismatch")
            for payload in (spec["controller"]["nominal_payload_kg"],spec["evaluator_only"]["physical_payload_kg"]):
                samples=[]
                for point in d["waypoints"]:
                    row=dict(index=point["index"],solved=point["solved"])
                    if point["solved"]:
                        row.update(knot(arm,point["q_rad"],payload,com))
                    samples.append(row)
                cells.append(dict(task_id=path["task_id"],task_sha256=path["task_sha256"],role=d["role"],
                                  design_sha256=design,payload_kg=payload,knots=samples))
    return dict(schema="daedalus.fixture_gravity.v1",split="development",ik_sha256=IK_SHA256,manifest_sha256=MANIFEST_SHA256,
                link_density_kg_m3=DENSITY,payload_center_tool_m=com,gravity_base_m_s2=gravity_vector().tolist(),
                verification_absolute_limit_nm=CHECK_ATOL_NM,cases=cells,
                scope="Nominal IK knots. Tube local X is axial, local Y/Z moments are bending. Static distributed tube "
                      "self-weight and distal rigid masses. Deflection is transverse forearm free-end displacement "
                      "relative to its clamped root. No closed-loop dynamics, joint compliance or physical testing.")


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
