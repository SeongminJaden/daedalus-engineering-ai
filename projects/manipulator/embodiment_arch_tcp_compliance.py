"""Forearm-only TCP translational compliance for arbitrary force directions at frozen arch poses."""
import argparse
import json
import math

import numpy as np
from core.assembly import forward_kinematics
from core.materials import get_material
from physics.mechanics.torsion import thin_closed_section
from . import embodiment_arch_wrench_stress as archive


def compliance(link, root, tcp):
    """Integrate unit-force strain-energy products, returning a symmetric base-frame m/N matrix."""
    section = link.genome.section
    props = link.genome.section_properties()
    material = get_material(link.genome.material_id)
    e, g = material.youngs_modulus_pa, material.shear_modulus_pa
    t = section.wall_thickness_m
    w, h = section.outer_width_m-t, section.outer_height_m-t
    j = thin_closed_section(1., w*h, t, 2*(w+h), g).torsion_constant_m4
    local_forces = root[:3,:3].T
    tcp_local = local_forces @ (tcp-root[:3,3])
    flex = np.diag([1/(g*j), 1/(e*props.i_y_m4), 1/(e*props.i_x_m4)])
    length = link.length_m
    axial = local_forces[0]
    matrix = length * np.outer(axial, axial) / (e * props.area_m2)
    # Products of bending moments are quadratic along this uniformly prismatic beam.
    for site in (-1/math.sqrt(3), 1/math.sqrt(3)):
        lever = tcp_local - [length*(1+site)/2, 0., 0.]
        moments = np.cross(lever, local_forces.T).T
        matrix += length/2 * moments.T @ flex @ moments
    return matrix


def study(force_n=1., displacement_cap_m=None):
    if not math.isfinite(force_n) or force_n < 0 or (displacement_cap_m is not None and
            (not math.isfinite(displacement_cap_m) or displacement_cap_m < 0)):
        raise ValueError("Force bound and supplied displacement cap must be finite and nonnegative")
    sources = archive.study()
    reference, thin = archive.origin.prior.arms()
    arms = {2: thin, 3: archive.origin.prior.dyn.arch.wall.section_arm(reference, (50,70,3))}
    rows = []
    for case in sources["cases"]:
        arm = arms[case["wall_mm"]]
        archive.verify_design(arm, case["design_sha256"])
        for r in case["samples"]:
            data = None
            if r["response"] is not None:
                pose = forward_kinematics(arm, r["q_rad"])
                matrix = compliance(arm.link("forearm"), pose.link_transforms["forearm"], pose.tool[:3,3])
                vals, vecs = np.linalg.eigh(matrix)
                axis = vecs[:,-1]
                axis *= np.sign(axis[np.argmax(np.abs(axis))])
                peak = float(vals[-1]*force_n)
                data = dict(matrix_base_m_per_n=matrix.tolist(), principal_m_per_n=vals.tolist(),
                            worst_force_axis_base=axis.tolist(), max_displacement_m=peak,
                            within_cap=None if displacement_cap_m is None else peak <= displacement_cap_m)
            rows.append(dict(policy=case["policy"], wall_mm=case["wall_mm"], design_sha256=case["design_sha256"],
                             reference_sha256=case["reference_sha256"], knot=r["knot"], q_rad=r["q_rad"], response=data))
    return dict(schema="daedalus.arch_tcp_compliance.v1", sources=sources["sources"], record_id=sources["record_id"],
                split=sources["split"], task_id=sources["task_id"], checkpoint_sha256=sources["checkpoint_sha256"],
                teacher_sha256=sources["teacher_sha256"], force_bound_n=force_n, displacement_cap_m=displacement_cap_m,
                samples=rows, scope="Frozen knots, arbitrary base-frame point force at TCP, rigid distal assembly, "
                "clamped forearm. Linear axial/bending and closed-cell torsional compliance only. "
                "Joint and shear flexibility, gravity preload, contact and hardware unassessed.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--force-n", type=float, default=1.)
    parser.add_argument("--displacement-cap-m", type=float)
    args = parser.parse_args()
    print(json.dumps(study(args.force_n, args.displacement_cap_m), indent=2, allow_nan=False))
