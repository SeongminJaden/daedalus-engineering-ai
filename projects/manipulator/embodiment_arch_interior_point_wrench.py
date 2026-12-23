"""Incremental static response at archived, directly solved interior-point IK states."""
import json
from core.assembly import forward_kinematics
from core.materials import get_material

from . import embodiment_arch_interior_point_ik as ik
from . import embodiment_arch_interior_wrench as beam

SOURCE = ("embodiment-arch-interior-point-ik-v1.json",
          "c00ce59b49a5a9defd41fe42c1a9797e35dd6af50b64b9e38c024a19a413e096")


def study():
    fixed = ik.route.local.base.fixed
    source = fixed.load(*SOURCE)
    route = fixed.load(*ik.route.SOURCE)
    if source["sources"][ik.route.SOURCE[0]] != ik.route.SOURCE[1]:
        raise ValueError("IK source route mismatch")
    scenario = fixed.load(*beam.registered.WRENCH)["lineage"]
    wrench = {k:scenario[k] for k in ("frame","force_n","free_couple_nm","offset_from_tcp_m")}
    zero = dict(wrench, force_n=[0.]*3, free_couple_nm=[0.]*3)
    cases = []
    for r in source["rows"]:
        arm = fixed.bc._changed_forearm_length(fixed.bc.build_arm(),r["forearm_change_m"])
        arm.tool_offset_m += route["extension_local_x_m"]
        if fixed.bc._digest(arm.model_dump(mode="json")) != r["design_sha256"]:
            raise ValueError("IK design mismatch")
        link = arm.link("forearm")
        section = link.genome.section
        material = get_material(link.genome.material_id)
        q = r["ik"]["retarget_q_rad"]
        pose = forward_kinematics(arm,q)
        if pose.tool_position().tolist() != r["achieved_m"]:
            raise ValueError("IK tool frame mismatch")
        load = unloaded = None
        if r["ik"]["position_status"] == "reached":
            coeff = beam.coefficients(link)
            load = beam.demand(arm,pose,wrench,coeff)
            unloaded = beam.demand(arm,pose,zero,coeff)
        cases.append(dict(case=r["case"],target_m=r["target_m"],target_sha256=r["target_sha256"],
                          pair_id=r["pair_id"],design_sha256=r["design_sha256"],forearm_change_m=r["forearm_change_m"],
                          q_sha256=fixed.bc._digest(q),status=r["ik"]["position_status"],residual_m=r["residual_m"],
                          length_m=link.length_m,section=section.model_dump(mode="json"),material=link.genome.material_id,
                          E_pa=material.youngs_modulus_pa,G_pa=material.shear_modulus_pa,load=load,zero_control=unloaded))
    return dict(schema="daedalus.arch_interior_point_wrench.v1",
                sources=dict([SOURCE,ik.route.SOURCE,beam.registered.WRENCH]),
                task=source["parent_task"],seed_sha256=source["seed_sha256"],wrench=wrench,cases=cases,
                scope="Static incremental axial/bending/closed-cell torsion of a clamped uniform forearm, "
                      "rigid distal links and joints. TCP displacement at the extended tool origin. "
                      "Gravity, dynamic loading, shear deformation, material allowables and hardware unassessed.")


if __name__ == "__main__":
    print(json.dumps(study(),indent=2,allow_nan=False))
