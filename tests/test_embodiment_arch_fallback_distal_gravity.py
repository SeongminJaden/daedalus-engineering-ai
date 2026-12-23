"""Generate via .venv/bin/python -m tests.test_embodiment_arch_fallback_distal_gravity."""
import json
from pathlib import Path

import numpy as np
from core.assembly import forward_kinematics, gravity_vector, position_jacobian, transform_point
from core.assembly.statics import _distal_links
from core.materials import get_material
from projects.manipulator import embodiment_arch_fallback_stock_interiors as segment
from projects.manipulator import embodiment_arch_interior_wrench as beam
from projects.manipulator.embodiment_fixture_section_screen import section_arm
from tests.test_embodiment_arch_fallback_forearm_weight import metrics

PARENT = ("embodiment-arch-fallback-forearm-weight-v1.json",
          "564023241ed2c1fef7be30eb2c535ad648201e5f31fde431dbd8df590936eec1")
ARCHIVE = Path(__file__).resolve().parents[1] / "docs/physical_ai/embodiment-arch-fallback-distal-gravity-v1.json"


def distal_wrench(bodies, tip_base, axes, gravity):
    forces = np.array([b["mass_kg"] * gravity for b in bodies])
    offsets = np.array([b["com_base_m"] for b in bodies]) - tip_base
    return axes.T @ forces.sum(axis=0), axes.T @ np.cross(offsets, forces).sum(axis=0)


def reproduce():
    grid = segment.support.grid
    fixed = grid.fixed
    parent = fixed.load(*PARENT)
    def load(name):
        return fixed.load(name, parent["sources"][name])
    stock = load("embodiment-arch-fallback-stock-interiors-v1.json")
    old = load("embodiment-arch-fallback-wall-samples-v1.json")
    route = load(grid.base.stock.SOURCE[0])
    arm = fixed.bc.build_arm()
    arm.tool_offset_m += route["extension_local_x_m"]
    arm.link("base_column").genome.section.outer_height_m = parent["base_outer_height_mm"] / 1000
    if fixed.bc._digest(arm.model_dump(mode="json")) != stock["design_sha256"]:
        raise ValueError("Reference arm mismatch")
    elbow, = (j for j in arm.joints if j.child == "forearm")
    distal_names = [n for n in _distal_links(arm, elbow.name) if n != "forearm"]
    g = gravity_vector()
    models = []
    for c, wall_control in zip(parent["candidates"], old["candidates"], strict=True):
        variant = section_arm(arm, (50, 70, c["wall_mm"]))
        if fixed.bc._digest(variant.model_dump(mode="json")) != c["design_sha256"] or c["design_sha256"] != wall_control["design_sha256"]:
            raise ValueError("Wall design mismatch")
        forearm = variant.link("forearm")
        flex, stress = beam.coefficients(forearm)
        end = np.array([forearm.length_m, 0., 0.])
        components = []
        for name in distal_names:
            body = variant.link(name)
            density = get_material(body.genome.material_id).density_kg_m3
            components.append(dict(name=name, link_sha256=fixed.bc._digest(body.model_dump(mode="json")),
                                   material=body.genome.material_id, density_kg_m3=density,
                                   mass_kg=body.mass_kg(density), com_local_m=body.com_local().tolist()))
        rows = []
        for p, src, wc in zip(stock["samples"], c["rows"], wall_control["samples"], strict=True):
            q = p["q_rad"]
            if fixed.bc._digest(q) != src["q_sha256"] or src["q_sha256"] != wc["q_sha256"] or p["fraction"] != src["fraction"]:
                raise ValueError("Sample mismatch")
            fk = forward_kinematics(variant, q)
            root = fk.link_transforms["forearm"]
            axes = root[:3,:3]
            tip = transform_point(root, end)
            lever = axes.T @ (fk.tool_position()-tip)
            bodies = []
            joint_torque = np.zeros(6)
            for body in components:
                tf = fk.link_transforms[body["name"]]
                com = transform_point(tf, body["com_local_m"])
                bodies.append(dict(name=body["name"], mass_kg=body["mass_kg"], com_base_m=com.tolist(),
                                   link_to_base=tf.tolist(), transform_sha256=fixed.bc._digest(tf.tolist())))
                jac = position_jacobian(variant, q, point_world=com, link_name=body["name"])
                joint_torque -= jac.T @ (body["mass_kg"] * g)
            def distal_result(gravity):
                f, mt = distal_wrench(bodies, tip, axes, gravity)
                response = flex @ np.r_[f, mt]
                d = axes @ (response[:3] + np.cross(response[3:], lever))
                return mt, metrics(f, mt + np.cross(end, f), d, stress)
            mt, distal = distal_result(g)
            _, zero = distal_result(np.zeros(3))
            external = src["external"]
            self_weight = src["forearm_self_weight"]
            old_total = src["combined"]
            def combined(first, second):
                keys = ("root_force_local_n", "root_moment_local_nm", "tcp_displacement_base_m")
                return metrics(*(np.add(first[k], second[k]) for k in keys), stress)
            total = combined(old_total, distal)
            if zero["peak_von_mises_pa"] or zero["tcp_displacement_m"] or combined(external, zero) != external:
                raise ValueError("Zero-gravity control mismatch")
            j = [j.name for j in variant.actuated_joints()].index(elbow.name)
            def elbow_hold(load):
                force_base = axes @ load["root_force_local_n"]
                moment_base = axes @ load["root_moment_local_nm"] + np.cross(root[:3,3]-fk.joint_origins[elbow.name], force_base)
                return -float(fk.joint_axes[elbow.name] @ moment_base)
            errors = [abs(elbow_hold(distal)-joint_torque[j]), abs(elbow_hold(total)-wc["static_hold_nm"][j])]
            if max(errors) > 1e-12:
                raise ValueError("Elbow torque differs from independent joint-space reference")
            rows.append(dict(fraction=src["fraction"], q_sha256=src["q_sha256"], body_poses=bodies,
                             external=external, forearm_self_weight=self_weight, distal_gravity=distal,
                             distal_tip_moment_local_nm=mt.tolist(), distal_joint_hold_nm=joint_torque.tolist(),
                             combined=total, elbow_hold_nm=elbow_hold(total), elbow_check_errors_nm=errors,
                             zero_gravity_matches_external=True))
        peaks = {}
        for name in ("distal_gravity", "combined"):
            peaks[name] = {}
            for k in ("peak_von_mises_pa", "tcp_displacement_m"):
                r = max(rows, key=lambda item: item[name][k])
                peaks[name][k] = dict(fraction=r["fraction"], value=r[name][k])
        models.append(dict(wall_mm=c["wall_mm"], design_sha256=c["design_sha256"], components=components,
                           components_sha256=fixed.bc._digest(components), samples=rows, sampled_maxima=peaks))
    return dict(schema="daedalus.arch_fallback_distal_gravity.v1", sources={**dict([PARENT]), **parent["sources"]},
                **{k:parent[k] for k in ("task","mode","target_m","target_sha256","seed_sha256","policy_contract_sha256",
                                         "checkpoint_file_sha256","pair_id","base_outer_height_mm","wrench")},
                tool_offset_m=arm.tool_offset_m, gravity_base_m_s2=g.tolist(), candidates=models,
                scope="Nine static poses with rigid wrist links and tool flange. Gravity acts on each stock center "
                      "of mass. Tool offset locates the TCP and has no separate inertial body. Attachments, payload, "
                      "actuators, bearings and fasteners have no registered masses here. Small-deflection clamped "
                      "forearm beam with axial, bending and closed-section torsion; no allowable or motion verdict.")


def render():
    return json.dumps(reproduce(), indent=2, allow_nan=False) + "\n"


def test_reproduction():
    assert ARCHIVE.read_bytes() == render().encode()


def test_distal_lineage_and_superposition():
    report = json.loads(ARCHIVE.read_text())
    for case in report["candidates"]:
        assert [b["name"] for b in case["components"]] == ["wrist_roll_body","wrist_pitch_body","tool_flange"]
        assert len(case["samples"]) == 9
        assert np.isclose(sum(b["mass_kg"] for b in case["components"]), .42299208, rtol=0, atol=1e-12)
        for row in case["samples"]:
            assert max(row["elbow_check_errors_nm"]) < 1e-12
            for key in ("root_corner_normals_pa", "tcp_displacement_base_m"):
                expected = np.sum([row[k][key] for k in ("external","forearm_self_weight","distal_gravity")], axis=0)
                np.testing.assert_allclose(row["combined"][key], expected, rtol=1e-13, atol=1e-12)


if __name__ == "__main__":
    ARCHIVE.write_text(render())
