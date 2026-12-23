"""Generate this static receipt with .venv/bin/python -m tests.test_embodiment_arch_fallback_forearm_weight."""
import json
import math
from pathlib import Path

import numpy as np
from core.assembly import forward_kinematics, gravity_vector
from core.materials import get_material
from projects.manipulator import embodiment_arch_fallback_stock_interiors as segment
from projects.manipulator import embodiment_arch_interior_wrench as beam
from projects.manipulator.embodiment_fixture_section_screen import section_arm
from projects.manipulator.payload_bending import _cantilever

PARENT = ("embodiment-arch-fallback-wall-samples-v1.json",
          "1ee271b4a43e566d0b1c3613ad9efc033f38872d98be7bdfff421a197f29c12b")
ARCHIVE = Path(__file__).resolve().parents[1] / "docs/physical_ai/embodiment-arch-fallback-forearm-weight-v1.json"


def weight_response(link, rotation, distal_lever_local, gravity):
    material = get_material(link.genome.material_id)
    force = link.mass_kg(material.density_kg_m3) * (rotation.T @ gravity)
    moment = np.cross(link.com_local(), force)
    if not np.array_equal(link.com_local(), [link.length_m / 2, 0., 0.]):
        raise ValueError("Uniform centroidal line load requires a midpoint center of mass")
    zero = np.zeros(3)
    _, tip, angle = _cantilever(link, zero, zero, force, material.youngs_modulus_pa)
    tip[0] = force[0] * link.length_m / (2 * material.youngs_modulus_pa * link.genome.section_properties().area_m2)
    tcp = rotation @ (tip + np.cross(angle, distal_lever_local))
    return force, moment, tcp


def metrics(force, moment, tcp, stress_matrix):
    stresses = stress_matrix @ np.r_[force, moment]
    return dict(root_force_local_n=force.tolist(), root_moment_local_nm=moment.tolist(),
                root_corner_normals_pa=stresses[:4].tolist(), torsion_shear_pa=float(stresses[4]),
                peak_von_mises_pa=math.hypot(max(abs(stresses[:4])), math.sqrt(3) * stresses[4]),
                tcp_displacement_base_m=tcp.tolist(), tcp_displacement_m=float(np.linalg.norm(tcp)))


def reproduce():
    grid = segment.support.grid
    fixed = grid.fixed
    source = fixed.load(*PARENT)
    stock_name = "embodiment-arch-fallback-stock-interiors-v1.json"
    stock = fixed.load(stock_name, source["sources"][stock_name])
    route_name = grid.base.stock.SOURCE[0]
    route = fixed.load(route_name, source["sources"][route_name])
    arm = fixed.bc.build_arm()
    arm.tool_offset_m += route["extension_local_x_m"]
    arm.link("base_column").genome.section.outer_height_m = source["base_outer_height_mm"] / 1000
    if fixed.bc._digest(arm.model_dump(mode="json")) != stock["design_sha256"]:
        raise ValueError("Source design differs")
    wrench = source["wrench"]
    candidates = []
    for archived in source["candidates"]:
        variant = section_arm(arm, (50, 70, archived["wall_mm"]))
        link = variant.link("forearm")
        coeff = beam.coefficients(link)
        if (fixed.bc._digest(variant.model_dump(mode="json")) != archived["design_sha256"] or
                link.mass_kg(archived["density_kg_m3"]) != archived["forearm_mass_kg"]):
            raise ValueError("Gauge mass or geometry mismatch")
        rows = []
        for pose, control in zip(stock["samples"], archived["samples"], strict=True):
            q = pose["q_rad"]
            if fixed.bc._digest(q) != control["q_sha256"] or pose["fraction"] != control["fraction"]:
                raise ValueError("Frozen joint state mismatch")
            fk = forward_kinematics(variant, q)
            root = fk.link_transforms["forearm"]
            rotation = root[:3, :3]
            lever = rotation.T @ (fk.tool_position() - root[:3, 3]) - [link.length_m, 0., 0.]
            f, m = beam.registered.beam.archive.root_wrench(fk, wrench["frame"], wrench["force_n"],
                                                            wrench["free_couple_nm"], wrench["offset_from_tcp_m"])
            ext = beam.demand(variant, fk, wrench, coeff)
            if any(ext[k] != control[k] for k in ext):
                raise ValueError("External-wrench response differs from the archived baseline")
            d = np.asarray(ext["tcp_displacement_base_m"])
            external = metrics(f, m, d, coeff[1])
            fw, mw, dw = weight_response(link, rotation, lever, gravity_vector())
            f0, m0, d0 = weight_response(link, rotation, lever, np.zeros(3))
            zero_check = metrics(f+f0, m+m0, d+d0, coeff[1]) == external
            if not zero_check or external["peak_von_mises_pa"] != ext["peak_von_mises_pa"]:
                raise ValueError("Superposition failed the zero-gravity control")
            rows.append(dict(fraction=control["fraction"], q_sha256=control["q_sha256"], external=external,
                             forearm_self_weight=metrics(fw, mw, dw, coeff[1]),
                             combined=metrics(f+fw, m+mw, d+dw, coeff[1]),
                             zero_gravity_reproduced_external=zero_check))
        maxima = {}
        for key in ("external", "forearm_self_weight", "combined"):
            maxima[key] = {}
            for metric in ("peak_von_mises_pa", "tcp_displacement_m"):
                witness = max(rows, key=lambda row: row[key][metric])
                maxima[key][metric] = dict(fraction=witness["fraction"], value=witness[key][metric])
        candidates.append(dict(**{k:archived[k] for k in ("wall_mm", "design_sha256", "material", "density_kg_m3",
                                                            "forearm_mass_kg")}, rows=rows, sampled_maxima=maxima))
    return dict(schema="daedalus.arch_fallback_forearm_weight.v1", sources={**dict([PARENT]), **source["sources"]},
                **{k:source[k] for k in ("task", "mode", "pair_id", "policy_contract_sha256", "checkpoint_file_sha256",
                                         "target_m", "target_sha256", "seed_sha256", "base_outer_height_mm", "wrench")},
                gravity_base_m_s2=gravity_vector().tolist(), candidates=candidates,
                scope="Static clamped uniform forearm with local X along the beam. Gravity acts only on forearm stock "
                      "as a uniform centroidal line load; the external wrench acts through the rigid distal tool. "
                      "Superpose signed corner stresses and displacement vectors before magnitudes. Root von Mises "
                      "uses axial/bending and torsional shear only. Combined beam result excludes downstream self-weight, "
                      "joint compliance, payload, dynamics, material allowables and continuous path extrema.")


def render():
    return json.dumps(reproduce(), indent=2, allow_nan=False) + "\n"


def test_exact_reproduction():
    assert ARCHIVE.read_bytes() == render().encode()


def test_uniform_load_integrals_and_superposition():
    link = segment.support.grid.fixed.bc.build_arm().link("forearm")
    props = link.genome.section_properties()
    e = get_material(link.genome.material_id).youngs_modulus_pa
    length = link.length_m
    f, moment, d = weight_response(link, np.eye(3), np.zeros(3), np.array([1., -2., 3.]))
    # Integrate axial strain and curvature from the free-side section forces.
    nodes, weights = np.polynomial.legendre.leggauss(3)
    remaining = length * (1 - nodes) / 2
    lever = np.array([np.dot(weights, remaining)/(2*e*props.area_m2),
                      np.dot(weights, remaining**3)/(4*e*props.i_x_m4),
                      np.dot(weights, remaining**3)/(4*e*props.i_y_m4)])
    np.testing.assert_allclose(d, f * lever, atol=0, rtol=1e-14)
    np.testing.assert_allclose(moment, [0., -length*f[2]/2, length*f[1]/2])
    a = json.loads(ARCHIVE.read_text())
    for c in a["candidates"]:
        assert len(c["rows"]) == 9
        for row in c["rows"]:
            assert row["zero_gravity_reproduced_external"]
            for key in ("root_corner_normals_pa", "tcp_displacement_base_m"):
                np.testing.assert_allclose(row["combined"][key], np.add(row["external"][key], row["forearm_self_weight"][key]),
                                           atol=1e-10, rtol=1e-14)


if __name__ == "__main__":
    ARCHIVE.write_text(render())
