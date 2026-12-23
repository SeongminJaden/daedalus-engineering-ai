"""Paired mass, inertia and static gravity demand at frozen direct-IK route configurations."""
import json
import math
import numpy as np
from core.assembly import forward_kinematics, gravity_vector
from physics.dynamics.equations import gravity_torques, mass_matrix
from physics.dynamics.inertia import link_inertia, parallel_axis
from . import embodiment_independent_point_design as design

SIZING = ("embodiment-base-height-bracket-v1.json","9b2140d767f8daf9580310ba4db40025e8370bc27a0919716107459fb6f7de30")
ROUTE = ("embodiment-independent-point-route-v1.json","b620130053697016367b969a0c5862cf25627a725290b0a119f4d9c9be2d7e54")


def study():
    load, bc = design.prior.load, design.prior.clone.bc
    route, sizing = load(*ROUTE), load(*SIZING)
    heights = (150.,sizing["bracket"]["observed_pass_mm"])
    if heights[1] != 144.140625 or sizing["route_sha256"] != route["ordered_route_sha256"]:
        raise ValueError("Selected geometry or route mismatch")
    masses = {r["height_mm"]:r["base_mass_kg"] for r in sizing["trials"]}
    cases = []
    for c in route["cases"]:
        original = bc._changed_forearm_length(bc.build_arm(),c["forearm_change_m"])
        if bc._digest(original.model_dump(mode="json")) != c["design_sha256"]:
            raise ValueError("Original design mismatch")
        arms,props = [],[]
        for h in heights:
            arm = original.model_copy(deep=True)
            link = arm.link("base_column")
            link.genome.section.outer_height_m = h/1000
            mass = link.mass_kg(design.DENSITY)
            if not math.isclose(mass,masses[h],abs_tol=1e-14,rel_tol=0):
                raise ValueError("Base mass mismatch")
            inertia = link_inertia(link,design.DENSITY)
            props.append(dict(height_mm=h,design_sha256=bc._digest(arm.model_dump(mode="json")),mass_kg=mass,
                              total_link_mass_kg=arm.total_mass_kg(design.DENSITY),com_link_m=link.com_local().tolist(),
                              centroid_tensor_link_kg_m2=inertia.tolist(),
                              origin_tensor_link_kg_m2=parallel_axis(inertia,mass,link.com_local()).tolist()))
            arms.append(arm)
        poses = [("route_start",c["route_start_q_rad"])]
        for r in c["rows"]:
            if r["status"] != "accepted":
                raise ValueError("Expected frozen accepted IK knot")
            poses.append((r["target_id"],r["sequential"]["proposed_q_rad"]))
        rows = []
        for target,q in poses:
            fk = [forward_kinematics(a,q) for a in arms]
            if not np.array_equal(fk[0].tool,fk[1].tool):
                raise ValueError("Geometry change moved TCP")
            torque = [gravity_torques(a,q,design.DENSITY) for a in arms]
            mdiff = mass_matrix(arms[1],q,design.DENSITY)-mass_matrix(arms[0],q,design.DENSITY)
            rows.append(dict(target=target,q_rad=q,q_sha256=bc._digest(q),holding_150_nm=torque[0].tolist(),
                             holding_selected_nm=torque[1].tolist(),holding_delta_nm=(torque[1]-torque[0]).tolist(),
                             mass_matrix_delta_kg_m2=mdiff.tolist()))
        cases.append(dict(parent_design_sha256=c["design_sha256"],forearm_change_m=c["forearm_change_m"],
                          base_properties=props,base_mass_delta_kg=props[1]["mass_kg"]-props[0]["mass_kg"],
                          centroid_tensor_delta_kg_m2=(np.array(props[1]["centroid_tensor_link_kg_m2"])-
                                                       props[0]["centroid_tensor_link_kg_m2"]).tolist(),
                          joint_names=[j.name for j in original.actuated_joints()],rows=rows))
    return dict(schema="daedalus.independent_base_gravity.v1",sizing_sha256=SIZING[1],route_file_sha256=ROUTE[1],
                ordered_route_sha256=route["ordered_route_sha256"],target_dataset_sha256=route["dataset_sha256"],
                density_kg_m3=design.DENSITY,gravity_base_m_s2=gravity_vector().tolist(),payload_kg=0.,cases=cases,
                scope="Uniform hollow stock along local +X. Modeled yaw joint is vertical; base mass has no "
                      "gravity lever about yaw and no downstream gravity demand. Frozen direct-IK knots. "
                      "Physical pedestal, mounting, motor ratings and dynamic tracking unassessed.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,allow_nan=False))
