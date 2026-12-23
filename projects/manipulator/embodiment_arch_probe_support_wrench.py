"""Compare fixed-wrench demand at paired clone and direct-IK support-map states."""
import json
import math

import numpy as np
from core.assembly import forward_kinematics
from core.materials import get_material
from . import embodiment_arch_probe_support_map as support
from . import embodiment_arch_interior_wrench as beam

SOURCE = ("embodiment-arch-probe-support-map-v1.json",
          "201bc28a5b8efdb87a344e53e3cdad814e86c460784ae073d3566aadba5766f6")


def study():
    fixed = support.grid.fixed
    source = fixed.load(*SOURCE)
    route_source = support.grid.base.stock.SOURCE
    route = fixed.load(*route_source)
    if source["sources"].get(route_source[0]) != route_source[1]:
        raise ValueError("Route lineage differs")
    scenario = fixed.load(*beam.registered.WRENCH)["lineage"]
    wrench = {k:scenario[k] for k in ("frame","force_n","free_couple_nm","offset_from_tcp_m")}
    zero = dict(wrench,force_n=[0.]*3,free_couple_nm=[0.]*3)
    coefficients = {}
    rows = []
    for case in source["cases"]:
        arm = fixed.bc._changed_forearm_length(fixed.bc.build_arm(),case["forearm_change_m"])
        arm.tool_offset_m += route["extension_local_x_m"]
        arm.link("base_column").genome.section.outer_height_m = case["height_mm"]/1000
        if fixed.bc._digest(arm.model_dump(mode="json")) != case["design_sha256"]:
            raise ValueError("Source design changed")
        for site in case["sites"] or []:
            if site["status"] != "evaluated":
                continue
            if (not site["inside_training_displacement_hull"] or site["direct_ik"]["position_status"]!="reached"
                    or fixed.bc._digest(site["increment"]["q_before_rad"]) != case["seed_sha256"]
                    or fixed.bc._digest(["arm_base","m",site["goal_m"]]) != site["target_sha256"]):
                raise ValueError("Unmatched seed, target or endpoint")
            states = {}
            for method,q,error in (("clone",site["increment"]["q_after_rad"],site["error_m"]),
                                   ("direct_ik",site["direct_ik"]["retarget_q_rad"],site["direct_ik"]["retarget_error_m"])):
                ref = forward_kinematics(arm,q)
                if not math.isclose(math.dist(ref.tool_position(),site["goal_m"]),error,abs_tol=1e-14,rel_tol=0):
                    raise ValueError("Source endpoint FK mismatch")
                walls = {}
                for wall in (2,4):
                    variant = beam.registered.prior.wall.section_arm(arm,(50,70,wall))
                    design = fixed.bc._digest(variant.model_dump(mode="json"))
                    pose = forward_kinematics(variant,q)
                    if ((wall == 4 and design != case["design_sha256"]) or not np.array_equal(pose.tool,ref.tool)
                            or not np.array_equal(pose.link_transforms["forearm"],ref.link_transforms["forearm"])):
                        raise ValueError("Wall substitution changed reference frames or design")
                    link = variant.link("forearm")
                    mat = get_material(link.genome.material_id)
                    link_id = fixed.bc._digest(link.model_dump(mode="json"))
                    if link_id not in coefficients:
                        coefficients[link_id] = beam.coefficients(link)
                    coeff = coefficients[link_id]
                    walls[str(wall)] = dict(design_sha256=design, material=link.genome.material_id,
                        section=link.genome.section.model_dump(mode="json"), E_pa=mat.youngs_modulus_pa,
                        G_pa=mat.shear_modulus_pa,length_m=link.length_m,load=beam.demand(variant,pose,wrench,coeff),
                        zero_load=beam.demand(variant,pose,zero,coeff))
                states[method] = dict(q_sha256=fixed.bc._digest(q),achieved_xyz_m=ref.tool_position().tolist(),
                                      residual_m=error,walls=walls)
            rows.append(dict(**{k:case[k] for k in ("pair_id","seed_sha256","design_sha256","height_mm","forearm_change_m")},
                             goal_m=site["goal_m"],target_sha256=site["target_sha256"],
                             response_sha256=fixed.bc._digest(site["response"]),states=states))
    return dict(schema="daedalus.arch_probe_support_wrench.v1",sources=dict([SOURCE,route_source,beam.registered.WRENCH]),
                task=source["task"],policy=source["policy"],wrench=wrench,zero_wrench=zero,rows=rows,
                scope="Static incremental response at fixed joint states, under a registered tool-frame load. "
                "Clamped uniform forearm with rigid distal chain, linear axial and bending response and "
                "closed-cell torsion. Base-height repeats share local kinematics. No gravity preload, "
                "inertia, wall-specific control replay, allowable or hardware evidence.")


if __name__ == "__main__":
    print(json.dumps(study(),indent=2,allow_nan=False))
