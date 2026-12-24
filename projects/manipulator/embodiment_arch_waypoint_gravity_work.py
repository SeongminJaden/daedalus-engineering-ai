"""Quasistatic gravity work on two synthetic paths between identical joint states.

Positive and negative joint work integrate the positive and negative parts of
holding torque times joint increment separately by trapezoidal quadrature.
Ideal signed work should equal the change in gravitational potential. Positive
joint work is a mechanical quantity. Electrical consumption, energy recovery,
friction, acceleration, timing, payload, and real drive ratings are unassessed.
"""
import json

import numpy as np
from core.assembly import joint_torques
from physics.dynamics.forward import potential_energy_j
from . import embodiment_arch_base_hold_torque as gravity
from . import embodiment_arch_waypoint_global_gap as clearance

SOURCE = ("embodiment-arch-waypoint-global-gap-v1.json",
          "34a6b13dc92da61dd6cedd9b0fb9a33c7be52c8125a3431df2a4d2a322bb26c0")
STRAIGHT = "embodiment-arch-abstention-resized-v1.json"


def integrate(legs, stride):
    positive = np.zeros(6)
    negative = np.zeros(6)
    for leg in legs:
        for left, right in zip(leg[::stride], leg[stride::stride]):
            dq = np.subtract(right["q_rad"], left["q_rad"])
            a, b = (dq * row["holding_nm"] for row in (left, right))
            positive += (np.maximum(a, 0) + np.maximum(b, 0)) / 2
            negative += (np.minimum(a, 0) + np.minimum(b, 0)) / 2
    return dict(positive_by_joint_j=positive.tolist(), negative_by_joint_j=negative.tolist(),
                positive_j=float(positive.sum()), negative_j=float(negative.sum()),
                signed_j=float((positive+negative).sum()))


def study():
    grid = clearance.local.grid
    fixed = grid.fixed
    route = fixed.load(*SOURCE)
    parent = fixed.load(STRAIGHT, route["sources"][STRAIGHT])
    direct, = [c for c in parent["cases"] if c["design_sha256"] == route["design_sha256"]
               and c["target_sha256"] == route["target_sha256"]]
    material = fixed.load(*gravity.COST)["cases"][0]
    density = material["density_kg_m3"]
    arm = fixed.bc._changed_forearm_length(fixed.bc.build_arm(), route["forearm_change_m"])
    arm.tool_offset_m += fixed.load(*grid.base.stock.SOURCE)["extension_local_x_m"]
    arm.link("base_column").genome.section.outer_height_m = route["height_mm"]/1000
    if (fixed.bc._digest(arm.model_dump(mode="json")) != route["design_sha256"]
            or any(link.genome.material_id != material["material_id"] for link in arm.links)):
        raise ValueError("Arm or material identity changed")
    start, via, end = route["q_vertices"]
    if (direct["ik"]["retarget_q_rad"] != end or fixed.bc._digest(start) != direct["seed_sha256"]
            or direct["gate"] != route["gate"]):
        raise ValueError("Model comparison requires the same endpoints and gate")
    delta_u = potential_energy_j(arm, end, density) - potential_energy_j(arm, start, density)
    cases = {}
    for name, vertices, intervals in (("straight", [start, end], 128), ("detour", [start, via, end], 64)):
        legs = []
        for leg_index, (left, right) in enumerate(zip(vertices, vertices[1:])):
            samples = []
            for i in range(intervals+1):
                t = i/intervals
                q = [(1-t)*a+t*b for a, b in zip(left, right, strict=True)]
                digest = fixed.bc._digest(q)
                if name == "detour":
                    witness = route["legs"][leg_index][4*i]
                else:
                    witness = direct["samples"][i//2] if i % 2 == 0 else None
                if witness is not None and (witness["q_sha256"] != digest or witness["fraction"] != t):
                    raise ValueError("Collision archive sample mismatch")
                samples.append(dict(q_rad=q, q_sha256=digest, fraction=t,
                                    holding_nm=joint_torques(arm, q, density).tolist()))
            legs.append(samples)
        fine = integrate(legs, 1)
        coarse = integrate(legs, 2)
        peak = np.max(np.abs([s["holding_nm"] for leg in legs for s in leg]), axis=0)
        cases[name] = dict(legs=legs, fine=fine, coarse=coarse, peak_abs_nm=peak.tolist(),
                           signed_work_minus_potential_j=fine["signed_j"]-delta_u)
    return dict(schema="daedalus.arch_waypoint_gravity_work.v1", scope=__doc__,
                sources=dict([SOURCE, gravity.COST, grid.base.stock.SOURCE,
                              (STRAIGHT, route["sources"][STRAIGHT])]),
                **{k:route[k] for k in ("task", "name", "target_sha256", "seed_sha256", "via_sha256",
                                        "design_sha256", "checkpoint_file_sha256", "gate")},
                material_id=material["material_id"], density_kg_m3=density, payload_kg=0,
                joint_names=[j.name for j in arm.actuated_joints()], potential_change_j=delta_u,
                stock_controls=dict(straight=direct["levels"][-1]["nonadjacent"],detour=route["nonadjacent"],
                                    detour_adjacent_counts=route["adjacent"]["status_counts"]), cases=cases)


if __name__ == "__main__":
    print(json.dumps(study(), sort_keys=True, separators=(",", ":"), allow_nan=False))
