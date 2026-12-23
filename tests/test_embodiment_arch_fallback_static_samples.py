"""Reproduce the nine static load cases from the frozen fallback segment.

Write the receipt with: .venv/bin/python -m tests.test_embodiment_arch_fallback_static_samples
"""
import json
import math
from pathlib import Path

import numpy as np
from core.assembly import forward_kinematics
from core.materials import get_material
from projects.manipulator import embodiment_arch_fallback_stock_interiors as segment
from projects.manipulator import embodiment_arch_interior_wrench as beam
from projects.manipulator import embodiment_arch_wrench_torque as torque

STOCK = ("embodiment-arch-fallback-stock-interiors-v1.json",
         "2d61c871993524909fb17a18eacedd6a05fd10f1ba7647d998a14c46f14d2cf4")
ARCHIVE = Path(__file__).resolve().parents[1] / "docs/physical_ai/embodiment-arch-fallback-static-samples-v1.json"


def reproduce():
    grid = segment.support.grid
    fixed = grid.fixed
    stock = fixed.load(*STOCK)
    parent = fixed.load(*segment.SOURCE)
    registration = beam.registered.WRENCH
    scenario = fixed.load(*registration)["lineage"]
    wrench = parent["wrench"]
    zero = dict(wrench, force_n=[0.]*3, free_couple_nm=[0.]*3)
    route_input = grid.base.stock.SOURCE
    route = fixed.load(*route_input)
    map_input = (segment.MAP, stock["sources"][segment.MAP])
    support = fixed.load(*map_input)
    case, = (row for row in support["cases"] if row["pair_id"] == stock["pair_id"]
             and row["design_sha256"] == stock["design_sha256"])
    arm = fixed.bc._changed_forearm_length(fixed.bc.build_arm(), case["forearm_change_m"])
    arm.tool_offset_m += route["extension_local_x_m"]
    arm.link("base_column").genome.section.outer_height_m = case["height_mm"] / 1000
    link = arm.link("forearm")
    mat = get_material(link.genome.material_id)
    identity = ("pair_id", "design_sha256", "task", "policy_contract_sha256", "target_sha256", "mode")
    if (any(parent[key] != stock[key] for key in identity) or
            stock["sources"][segment.SOURCE[0]] != segment.SOURCE[1] or
            stock["sources"][route_input[0]] != route_input[1] or
            any(wrench[k] != scenario[k] for k in wrench) or
            fixed.bc._digest(arm.model_dump(mode="json")) != parent["design_sha256"] or
            mat.density_kg_m3 != parent["static_hold_density_kg_m3"]):
        raise ValueError("Frozen route, design, wrench or material changed")
    coeff = beam.coefficients(link)
    samples = []
    for pose in stock["samples"]:
        q = pose["q_rad"]
        if fixed.bc._digest(q) != pose["q_sha256"]:
            raise ValueError("Joint state changed")
        fk = forward_kinematics(arm, q)
        load = beam.demand(arm, fk, wrench, coeff)
        gravity = torque.gravity_torques(arm, q, mat.density_kg_m3)
        external = torque.external_torque(arm, q, wrench["force_n"], wrench["free_couple_nm"],
                                          wrench["offset_from_tcp_m"], frame=wrench["frame"])
        hold = gravity - external
        samples.append(dict(fraction=pose["fraction"], q_sha256=pose["q_sha256"], **load,
                            external_nm=external.tolist(), static_hold_nm=hold.tolist(),
                            zero_wrench=dict(**beam.demand(arm, fk, zero, coeff), static_hold_nm=gravity.tolist())))
        if pose["fraction"] in (0, 1):
            control = parent["before" if pose["fraction"] == 0 else "after"]
            if (pose["q_sha256"] != control["q_sha256"] or hold.tolist() != control["static_hold_nm"] or
                    (fk.tool_position() + load["tcp_displacement_base_m"]).tolist() != control["loaded_xyz_m"]):
                raise ValueError("Fallback endpoint failed to reproduce")

    def peak(key):
        row = max(samples, key=lambda r: r[key])
        return dict(fraction=row["fraction"], value=row[key])
    joint_peaks = []
    for i, joint in enumerate(arm.actuated_joints()):
        row = max(samples, key=lambda r: abs(r["static_hold_nm"][i]))
        joint_peaks.append(dict(joint=joint.name, fraction=row["fraction"], signed_nm=row["static_hold_nm"][i]))
    return dict(schema="daedalus.arch_fallback_static_samples.v1", sources=dict([STOCK, segment.SOURCE,
                registration, route_input, map_input]), **{k:stock[k] for k in identity}, target_m=stock["target_m"],
                wrench=wrench, material=link.genome.material_id, density_kg_m3=mat.density_kg_m3,
                E_pa=mat.youngs_modulus_pa, G_pa=mat.shear_modulus_pa, section=link.genome.section.model_dump(mode="json"),
                samples=samples, sampled_maxima=dict(root_von_mises_pa=peak("peak_von_mises_pa"),
                tcp_displacement_m=peak("tcp_displacement_m"), absolute_joint_hold_witnesses=joint_peaks),
                scope="Nine fixed joint states. Beam response is incremental under the external tool-frame wrench "
                      "on a clamped uniform forearm with rigid distal chain. Static joint holding demand includes "
                      "self-weight minus external generalized torque. Zero-wrench holding demand includes self-weight. "
                      "No allowable, actuator rating, inter-sample extremum, path feasibility or dynamic response assessed.")


def render():
    return json.dumps(reproduce(), indent=2, allow_nan=False) + "\n"


def test_byte_reproduction():
    assert ARCHIVE.read_bytes() == render().encode()


def test_pose_controls_and_static_equilibrium():
    result = json.loads(ARCHIVE.read_text())
    assert [s["fraction"] for s in result["samples"]] == [i / 8 for i in range(9)]
    assert len({s["q_sha256"] for s in result["samples"]}) == 9
    for s in result["samples"]:
        zero = s["zero_wrench"]
        assert zero["peak_von_mises_pa"] == zero["tcp_displacement_m"] == 0
        assert math.isclose(math.hypot(*s["tcp_displacement_base_m"]), s["tcp_displacement_m"])
        assert len(s["static_hold_nm"]) == 6
        np.testing.assert_allclose(np.add(s["static_hold_nm"], s["external_nm"]), zero["static_hold_nm"], atol=1e-14, rtol=0)
    assert result["section"]["wall_thickness_m"] == .004


if __name__ == "__main__":
    ARCHIVE.write_text(render())
