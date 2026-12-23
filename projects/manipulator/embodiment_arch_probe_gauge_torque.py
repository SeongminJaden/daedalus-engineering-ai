"""Static required holding torque and gauge-dependent mass at paired support-map endpoints."""
import json
import math

import numpy as np
from core.assembly import forward_kinematics, gravity_vector
from core.materials import get_material
from . import embodiment_arch_probe_gauge_frontier as frontier
from . import embodiment_arch_wrench_torque as torque

SOURCE = ("embodiment-arch-probe-gauge-frontier-v1.json",
          "58acd65f9200b4c0cf80d9bbff68580fb9660f54773922222ab398681d554d73")


def projected(pose, joints, point, force, couple):
    return np.array([pose.joint_axes[j.name] @ (np.cross(point-pose.joint_origins[j.name],force)+couple)
                     for j in joints])


def study():
    prior = frontier.prior
    fixed = prior.support.grid.fixed
    src = fixed.load(*SOURCE)
    mapped = fixed.load(*prior.SOURCE)
    route_file = prior.support.grid.base.stock.SOURCE
    route = fixed.load(*route_file)
    if any(src["sources"].get(k)!=v for k,v in (prior.SOURCE,route_file)):
        raise ValueError("Parent source mismatch")
    w = src["wrench"]
    cases = []
    for row in src["rows"]:
        record, = (c for c in mapped["cases"] if c["design_sha256"]==row["design_sha256"])
        site, = (s for s in record["sites"] if s["target_sha256"]==row["target_sha256"])
        if record["seed_sha256"]!=row["seed_sha256"] or fixed.bc._digest(site["response"])!=row["response_sha256"]:
            raise ValueError("Seed or frozen response mismatch")
        arm = fixed.bc._changed_forearm_length(fixed.bc.build_arm(),row["forearm_change_m"])
        arm.tool_offset_m += route["extension_local_x_m"]
        arm.link("base_column").genome.section.outer_height_m = row["height_mm"]/1000
        if fixed.bc._digest(arm.model_dump(mode="json"))!=row["design_sha256"]:
            raise ValueError("Parent geometry mismatch")
        candidates = []
        for candidate in row["candidates"]:
            wall = candidate["wall_mm"]
            if wall not in (2.5,3,4):
                continue
            variant = prior.beam.registered.prior.wall.section_arm(arm,(50,70,wall))
            if fixed.bc._digest(variant.model_dump(mode="json"))!=candidate["design_sha256"]:
                raise ValueError("Gauge design mismatch")
            link = variant.link("forearm")
            density = get_material(link.genome.material_id).density_kg_m3
            mass = link.mass_kg(density)
            if mass!=candidate["forearm_mass_kg"] or any(l.genome.material_id!=link.genome.material_id for l in variant.links):
                raise ValueError("Parent mass or material mismatch")
            states = {}
            for method,q in (("clone",site["increment"]["q_after_rad"]),("direct_ik",site["direct_ik"]["retarget_q_rad"])):
                if fixed.bc._digest(q)!=candidate["states"][method]["q_sha256"]:
                    raise ValueError("Endpoint q mismatch")
                pose = forward_kinematics(variant,q)
                rot = pose.tool[:3,:3]
                position = pose.tool_position()+rot@w["offset_from_tcp_m"]
                joints = variant.actuated_joints()
                independent = projected(pose,joints,position,rot@w["force_n"],rot@w["free_couple_nm"])
                external = torque.external_torque(variant,q,w["force_n"],w["free_couple_nm"],w["offset_from_tcp_m"],frame=w["frame"])
                gravity = torque.gravity_torques(variant,q,density)
                zero_external = torque.external_torque(variant,q,[0.]*3,[0.]*3,w["offset_from_tcp_m"],frame=w["frame"])
                required = gravity-external
                if not np.allclose(independent,external,atol=1e-14,rtol=0) or np.any(zero_external):
                    raise ValueError("Tool load projection mismatch")
                transform = pose.link_transforms["forearm"]
                com = transform[:3,:3]@link.com_local()+transform[:3,3]
                upstream = joints[:next(i+1 for i,j in enumerate(joints) if j.child=="forearm")]
                per_kg = np.zeros(len(joints))
                per_kg[:len(upstream)] = -projected(pose,upstream,com,gravity_vector(),np.zeros(3))
                delta_error = None
                if candidates:
                    ref = candidates[0]
                    delta = required-np.array(ref["states"][method]["required_hold_nm"])
                    delta_error = float(max(abs(delta-per_kg*(mass-ref["forearm_mass_kg"]))))
                    if delta_error>1e-12 or ref["states"][method]["external_nm"]!=external.tolist():
                        raise ValueError("Gauge change is inconsistent with added forearm weight")
                states[method] = dict(q_sha256=fixed.bc._digest(q),external_nm=external.tolist(),
                    zero_wrench_hold_nm=(gravity-zero_external).tolist(),required_hold_nm=required.tolist(),
                    independent_axis_projection_error_nm=float(max(abs(independent-external))),
                    delta_vs_thinnest_mass_balance_error_nm=delta_error)
            candidates.append(dict(wall_mm=wall,design_sha256=candidate["design_sha256"],density_kg_m3=density,
                                   forearm_mass_kg=mass,states=states,paired_structural_maxima=candidate["worst"]))
        cases.append(dict(**{k:v for k,v in row.items() if k not in ("candidates","least_tested_eligible_wall_mm")},
                          candidates=candidates))
    return dict(schema="daedalus.arch_probe_gauge_torque.v1",sources=dict([SOURCE,prior.SOURCE,route_file]),
                task=src["task"],policy_contract_sha256=src["policy_contract_sha256"],wrench=w,
                joint_names=[j.name for j in joints],gravity_m_s2=gravity_vector().tolist(),cases=cases,
                scope="Static rigid equilibrium, no payload. Actuator holding torque = gravity compensation "
                "minus generalized externally applied tool load. Gauge mass and gravity use the pinned material "
                "density. Imported structural maxima are incremental under the external wrench only. No "
                "actuator ratings, dynamic/thermal demand, gravity beam stress or hardware qualification.")


if __name__ == "__main__":
    print(json.dumps(study(),indent=2,allow_nan=False))
