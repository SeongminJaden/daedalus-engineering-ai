"""Linear forearm angular response to a common task-frame pure couple at paired IK knots."""
import json
import numpy as np
from core.assembly import forward_kinematics
from core.materials import get_material
from physics.mechanics.torsion import thin_closed_section
from . import embodiment_independent_point_design as design

POSITION = ("embodiment-independent-point-route-v1.json","b620130053697016367b969a0c5862cf25627a725290b0a119f4d9c9be2d7e54")
POSE = ("embodiment-independent-pose-route-v1.json","ff2f5e83b6085392896c1b89be5f6965004b8773bd42f995b5e22671283dfaff")


def response(link, rotation, moment_base):
    sec = link.genome.section
    props = link.genome.section_properties()
    mat = get_material(link.genome.material_id)
    t = sec.wall_thickness_m
    h, w = sec.outer_height_m-t, sec.outer_width_m-t
    moments = rotation.T @ moment_base
    twist = thin_closed_section(moments[0], w*h, t, 2*(w+h), mat.shear_modulus_pa)
    angle = link.length_m * np.array([twist.twist_rad_per_m,
                                      moments[1]/(mat.youngs_modulus_pa*props.i_y_m4),
                                      moments[2]/(mat.youngs_modulus_pa*props.i_x_m4)])
    return dict(moment_local_nm=moments.tolist(),rotation_vector_local_rad=angle.tolist(),
                rotation_vector_base_rad=(rotation@angle).tolist(),twist_rad=float(angle[0]),
                bending_slope_rad=float(np.linalg.norm(angle[1:])),total_angle_rad=float(np.linalg.norm(angle)))


def study():
    bc=design.prior.clone.bc
    pos,pose=(design.prior.load(*s) for s in (POSITION,POSE))
    orientation=np.asarray(pose["orientation_base"])
    moment=orientation[:,2]
    cases=[]
    for a in pos["cases"]:
        b,=[c for c in pose["cases"] if c["design_sha256"]==a["design_sha256"]]
        arm=bc._changed_forearm_length(bc.build_arm(),a["forearm_change_m"])
        if bc._digest(arm.model_dump(mode="json"))!=a["design_sha256"]:
            raise ValueError("Source design mismatch")
        link=arm.link("forearm")
        rows=[]
        for p,f in zip(a["rows"],b["rows"],strict=True):
            if (p["goal_m"]!=f["goal_m"] or p["target_id"]!=bc._digest(["arm_base","m",p["goal_m"]])
                    or f["pose_target_id"]!=bc._digest([p["target_id"],pose["orientation_base"]])):
                raise ValueError("Cartesian target mismatch")
            row=dict(target_id=p["target_id"],pose_target_id=f["pose_target_id"],goal_m=p["goal_m"])
            for mode,src in (("position_only",p),("fixed_orientation",f)):
                data=dict(source_status=src["status"],angular_response=None)
                if src["status"]=="accepted":
                    q=p["sequential"]["proposed_q_rad"] if mode=="position_only" else f["solution"]["q_rad"]
                    rot=forward_kinematics(arm,q).link_transforms["forearm"][:3,:3]
                    data.update(q_sha256=bc._digest(q),angular_response=response(link,rot,moment))
                row[mode]=data
            rows.append(row)
        cases.append(dict(design_sha256=a["design_sha256"],forearm_change_m=a["forearm_change_m"],
                          forearm_length_m=link.length_m,material_id=link.genome.material_id,
                          section=link.genome.section.model_dump(mode="json"),rows=rows,excluded=a["excluded_control"]))
    return dict(schema="daedalus.route_couple_drift.v1",sources=dict([POSITION,POSE]),couple_base_nm=moment.tolist(),
                cases=cases,scope="Authored 1 Nm pure couple around the same target-frame Z at all knots and both IK "
                "postures. Forearm-only clamped uniform beam, rigid distal stock, Euler-Bernoulli bending and "
                "thin-wall Saint-Venant torsion. Incremental linear angles only. No gravity, joint flexibility, "
                "control feedback, material allowable or physical measurement.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,allow_nan=False))
