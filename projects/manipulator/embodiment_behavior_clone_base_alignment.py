"""Register one short-arm base stock rotation and its corresponding inertial properties."""
import json

import numpy as np

from core.assembly import forward_kinematics, geometric_jacobian
from geometry.cad_export.assembly import _place
from geometry.cad_export.hollow_rect import build_solid
from geometry.cad_export.kernel import find_kernel
from physics.dynamics.equations import mass_matrix
from physics.dynamics.inertia import link_inertia, parallel_axis
from . import embodiment_behavior_clone_wall_feedback as matched

SOURCE = "embodiment-behavior-clone-pose-support-v1.json"
SOURCE_SHA = "71680808bc99886467b82d2edb682523456d95b594c5de43e876e4204ec928fc"
DENSITY = 2700.
# Rigid transform from stock coordinate components to base-link coordinates.
ALIGN = np.array([[0., -1., 0.], [1., 0., 0.], [0., 0., 1.]])


def properties(link, rot):
    mass = link.mass_kg(DENSITY)
    com = rot @ link.com_local()
    inertia = rot @ link_inertia(link, DENSITY) @ rot.T
    return dict(mass_kg=mass, com_m=com.tolist(), com_inertia_kg_m2=inertia.tolist(),
                origin_inertia_kg_m2=parallel_axis(inertia, mass, com).tolist())


def joint_inertia(arm, q, prop):
    frame = forward_kinematics(arm, q).link_transforms["base_column"]
    rot = frame[:3, :3]
    jac = geometric_jacobian(arm, q, point_world=frame[:3, 3]+rot@prop["com_m"], link_name="base_column")
    return prop["mass_kg"]*(jac[:3].T @ jac[:3]) + jac[3:].T @ rot @ prop["com_inertia_kg_m2"] @ rot.T @ jac[3:]


def measure_cad(link, rot, kernel):
    if kernel is None:
        return None
    from OCP.BRepGProp import BRepGProp
    from OCP.GProp import GProp_GProps
    sec = link.genome.section
    stock = build_solid(link.length_m, sec.outer_width_m, sec.outer_height_m, sec.wall_thickness_m,
                        kernel, link_frame=True)
    transform = np.eye(4)
    transform[:3, :3] = rot
    placed = _place(stock, transform, kernel)
    wrapped = placed.wrapped
    props = GProp_GProps()
    BRepGProp.VolumeProperties_s(wrapped, props)
    com = np.array(props.CentreOfMass().Coord())/1000
    tensor = props.MatrixOfInertia()
    inertia = DENSITY*1e-15*np.array([[tensor.Value(i,j) for j in (1,2,3)] for i in (1,2,3)])
    # End faces have an inner and outer wire. Select by projection along the stock.
    faces = placed.faces() if kernel.name=="build123d" else placed.Faces()
    if kernel.name=="build123d":
        ends = [np.array(tuple(f.center()))/1000 for f in faces if len(f.wires())==2]
    else:
        ends = [np.array(f.Center().toTuple())/1000 for f in faces if len(f.Wires())==2]
    if len(ends)!=2:
        raise ValueError("Expected two annular end faces")
    ends.sort(key=lambda c: c @ rot[:, 0])
    return dict(mass_kg=props.Mass()*1e-9*DENSITY, com_m=com.tolist(), com_inertia_kg_m2=inertia.tolist(),
                proximal_face_center_m=ends[0].tolist(), distal_face_center_m=ends[1].tolist())


def study():
    src = matched.fb.dynamics.load(SOURCE, SOURCE_SHA)
    _, _, pair, _, _, arm, key = matched.inputs()
    if src["plant_sha256"]!=key or src["task_id"]!=pair["task_id"]:
        raise ValueError("Changed short arm or development task")
    link = arm.link("base_column")
    shoulder = np.array(arm.actuated_joints()[1].origin)[:3,3]
    axis = np.array(arm.actuated_joints()[0].axis)
    kernel = find_kernel()
    default = properties(link, np.eye(3))
    rows = {}
    for name, rot in (("original",np.eye(3)), ("aligned",ALIGN)):
        prop = properties(link,rot)
        cad = measure_cad(link,rot,kernel)
        residual = None
        if cad is not None:
            residual = dict(mass_kg=abs(cad["mass_kg"]-prop["mass_kg"]),
                com_m=float(np.linalg.norm(np.array(cad["com_m"])-prop["com_m"])),
                max_tensor_entry_kg_m2=float(np.max(abs(np.array(cad["com_inertia_kg_m2"])-prop["com_inertia_kg_m2"]))),
                proximal_face_error_m=float(np.linalg.norm(cad["proximal_face_center_m"])),
                distal_face_to_shoulder_m=float(np.linalg.norm(np.array(cad["distal_face_center_m"])-shoulder)))
        transform = np.eye(4)
        transform[:3,:3] = rot
        distal = rot @ np.array([link.length_m, 0., 0.])
        rows[name] = dict(stock_to_base_transform=transform.tolist(), properties=prop, cad=cad,
                          analytic_distal_face_to_shoulder_m=float(np.linalg.norm(distal-shoulder)),
                          cad_vs_model=residual, base_yaw_inertia_kg_m2=float(axis@prop["origin_inertia_kg_m2"]@axis),
                          matches_default_com_and_tensor=(prop==default))
    samples = []
    for knot in pair["policies"]["learned"]["knots"]:
        q=knot["q_rad"]
        old = joint_inertia(arm,q,default)
        new = joint_inertia(arm,q,rows["aligned"]["properties"])
        delta = new-old
        original = mass_matrix(arm,q,DENSITY)
        samples.append(dict(time_s=knot["time_s"], original_base_yaw_total_kg_m2=float(original[0,0]),
                            aligned_base_yaw_total_kg_m2=float((original+delta)[0,0]),
                            max_change_outside_yaw_diagonal=float(np.max(abs(delta.flatten()[1:])))))
    return matched.fb.bc.seal(dict(schema="daedalus.bc_base_alignment.v1", source_sha256=SOURCE_SHA,
        plant_sha256=key, task_id=pair["task_id"], density_kg_m3=DENSITY, kernel=kernel.name if kernel else None,
        shoulder_origin_in_base_m=shoulder.tolist(), base_yaw_axis=axis.tolist(), cases=rows, frozen_knots=samples,
        scope="Stock-to-base rotation only on this design. Shoulder joint and all FK frames are unchanged. "
              "CAD end-face centroids and volume inertia measured independently when the optional kernel exists. "
              "The dependency-free analytic rows transform COM and centroidal inertia together. "
              "Joint-space comparison replaces only this link contribution to the existing dynamics mass matrix. "
              "Existing generic controller and plant retain original stock properties. No retargeting or rollout."))


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, sort_keys=True, allow_nan=False))
