"""Regenerate with .venv/bin/python -m tests.test_embodiment_arch_fallback_wall_samples."""
import json
from pathlib import Path

import numpy as np
from core.assembly import forward_kinematics
from core.materials import get_material
from projects.manipulator import embodiment_arch_fallback_stock_interiors as segment
from projects.manipulator import embodiment_arch_interior_wrench as beam
from projects.manipulator import embodiment_arch_wrench_torque as torque
from projects.manipulator.embodiment_fixture_section_screen import section_arm

BASELINE = ("embodiment-arch-fallback-static-samples-v1.json",
            "f4987bb66ebe975d159bcfc1e1ea142c103f862a1bc559c0f38a6ab5c868e67e")
STOCK = "embodiment-arch-fallback-stock-interiors-v1.json"
ARCHIVE = Path(__file__).resolve().parents[1] / "docs/physical_ai/embodiment-arch-fallback-wall-samples-v1.json"


def reproduce():
    fixed = segment.support.grid.fixed
    source = fixed.load(*BASELINE)
    parents = {name: fixed.load(name, digest) for name, digest in source["sources"].items()}
    stock = parents[STOCK]
    parent = parents[segment.SOURCE[0]]
    route = parents[segment.support.grid.base.stock.SOURCE[0]]
    case, = (r for r in parents[segment.MAP]["cases"] if r["design_sha256"] == source["design_sha256"]
             and r["pair_id"] == source["pair_id"])
    arm = fixed.bc._changed_forearm_length(fixed.bc.build_arm(), case["forearm_change_m"])
    arm.tool_offset_m += route["extension_local_x_m"]
    arm.link("base_column").genome.section.outer_height_m = case["height_mm"] / 1000
    identity = ("pair_id", "task", "mode", "policy_contract_sha256", "target_sha256", "target_m")
    if (fixed.bc._digest(arm.model_dump(mode="json")) != source["design_sha256"] or
            any(source[k] != stock[k] or source[k] != parent[k] for k in identity) or
            parent["policy_command"] is not None):
        raise ValueError("Fallback, design or target mismatch")
    w = source["wrench"]
    if parent["wrench"] != w or w != {k: parents[beam.registered.WRENCH[0]]["lineage"][k] for k in w}:
        raise ValueError("Wrench registration mismatch")
    candidates = []
    for wall in (2, 3, 4):
        variant = section_arm(arm, (50, 70, wall))
        link = variant.link("forearm")
        material = get_material(link.genome.material_id)
        density = material.density_kg_m3
        if any(item.genome.material_id != link.genome.material_id for item in variant.links):
            raise ValueError("Common density holding model requires a common material")
        coeff = beam.coefficients(link)
        samples = []
        for pose, ref in zip(stock["samples"], source["samples"], strict=True):
            q = pose["q_rad"]
            fk = forward_kinematics(variant, q)
            original = forward_kinematics(arm, q)
            if (pose["fraction"] != ref["fraction"] or fixed.bc._digest(q) != pose["q_sha256"]
                    or ref["q_sha256"] != pose["q_sha256"] or not np.array_equal(fk.tool, original.tool)
                    or not np.array_equal(fk.link_transforms["forearm"], original.link_transforms["forearm"])):
                raise ValueError("Unpaired pose or load frame")
            load = beam.demand(variant, fk, w, coeff)
            gravity = torque.gravity_torques(variant, q, density)
            external = torque.external_torque(variant, q, w["force_n"], w["free_couple_nm"], w["offset_from_tcp_m"], frame=w["frame"])
            hold = (gravity - external).tolist()
            if external.tolist() != ref["external_nm"] or (wall == 4 and
                    (any(load[k] != ref[k] for k in load) or hold != ref["static_hold_nm"] or
                     gravity.tolist() != ref["zero_wrench"]["static_hold_nm"])):
                raise ValueError("Fixed external demand or 4 mm baseline changed")
            samples.append(dict(fraction=pose["fraction"], q_sha256=pose["q_sha256"], **load,
                                zero_wrench_hold_nm=gravity.tolist(), static_hold_nm=hold))
        maxima = {}
        for key in ("peak_von_mises_pa", "tcp_displacement_m"):
            peak = max(samples, key=lambda row: row[key])
            maxima[key] = dict(fraction=peak["fraction"], value=peak[key])
        maxima["absolute_joint_hold_witnesses"] = []
        for i, joint in enumerate(variant.actuated_joints()):
            peak = max(samples, key=lambda row: abs(row["static_hold_nm"][i]))
            maxima["absolute_joint_hold_witnesses"].append(dict(joint=joint.name, fraction=peak["fraction"],
                                                                signed_nm=peak["static_hold_nm"][i]))
        mass = link.mass_kg(density)
        candidates.append(dict(wall_mm=wall, design_sha256=fixed.bc._digest(variant.model_dump(mode="json")),
                               material=link.genome.material_id, density_kg_m3=density, forearm_mass_kg=mass,
                               mass_delta_vs_4mm_kg=mass-arm.link("forearm").mass_kg(density), samples=samples,
                               sampled_maxima=maxima))
    if candidates[-1]["design_sha256"] != source["design_sha256"]:
        raise ValueError("4 mm design identity mismatch")
    return dict(schema="daedalus.arch_fallback_wall_samples.v1", sources=dict([BASELINE], **source["sources"]),
                **{k:source[k] for k in identity}, checkpoint_file_sha256=parent["checkpoint_file_sha256"],
                seed_sha256=parent["seed_sha256"], hull_violation_m=parent["hull_violation_m"], policy_command=None,
                source_design_sha256=source["design_sha256"], outer_width_m=.05, outer_height_m=.07,
                base_outer_height_mm=case["height_mm"], wrench=w, candidates=candidates,
                scope="Same nine untimed direct-IK fallback joint states for each wall. Static incremental "
                      "clamped-forearm beam demand under the registered external wrench. Rigid holding torque "
                      "includes modeled self-weight. No policy calls, dynamic loads, allowable or hardware ratings.")


def render():
    return json.dumps(reproduce(), indent=2, allow_nan=False) + "\n"


def test_byte_reproduction():
    assert ARCHIVE.read_bytes() == render().encode()


def test_mass_equilibrium_and_wall_order_at_every_pose():
    archive = json.loads(ARCHIVE.read_text())
    candidates = archive["candidates"]
    assert [c["wall_mm"] for c in candidates] == [2, 3, 4]
    assert len({c["design_sha256"] for c in candidates}) == 3
    assert all(len(c["samples"]) == 9 for c in candidates)
    mass = []
    for c in candidates:
        t = c["wall_mm"] / 1000
        area = .05*.07 - (.05-2*t)*(.07-2*t)
        mass.append(c["forearm_mass_kg"] / area)
    np.testing.assert_allclose(mass, mass[0], rtol=1e-12)
    for rows in zip(*(c["samples"] for c in candidates), strict=True):
        assert len({r["q_sha256"] for r in rows}) == 1
        for key in ("peak_von_mises_pa", "tcp_displacement_m"):
            assert rows[0][key] > rows[1][key] > rows[2][key]
        external = [np.subtract(r["zero_wrench_hold_nm"], r["static_hold_nm"]) for r in rows]
        np.testing.assert_allclose(external[1:], [external[0]] * 2, rtol=0, atol=1e-14)


if __name__ == "__main__":
    ARCHIVE.write_text(render())
