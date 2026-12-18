"""Combine a separate forearm bench-load case with sampled settling and torque verdicts."""
import argparse
from dataclasses import replace
import json
import math

from core.materials import get_material
from .arm import build_arm, starting_sections
from .embodiment_pilot import _digest
from .embodiment_settling import settling_rows
from .startup_torque import _changed_forearm_length


def forearm_screen(arm,force_n,stress_limit_pa,deflection_limit_m):
    if any(not math.isfinite(x) or x<=0 for x in (stress_limit_pa,deflection_limit_m)):
        raise ValueError("Supply positive finite structural allowables")
    if not math.isfinite(force_n) or force_n<0:
        raise ValueError("Supply a finite nonnegative tip load magnitude")
    link = arm.link("forearm")
    section = link.genome.section
    props = link.genome.section_properties()
    material = get_material(link.genome.material_id)
    length = link.length_m
    stress = force_n*length/props.s_x_m3
    bending = force_n*length**3/(3*material.youngs_modulus_pa*props.i_x_m4)
    # Same two-web effective shear area used by physics/warp_kernels/kernels.py.
    shear_area = 2*section.wall_thickness_m*section.outer_height_m
    shear = force_n*length/(material.shear_modulus_pa*shear_area)
    deflection = bending+shear
    return dict(model="root_fixed_forearm_local_transverse_tip_force",tip_load_n=force_n,length_m=length,
                youngs_modulus_pa=material.youngs_modulus_pa,shear_modulus_pa=material.shear_modulus_pa,
                effective_shear_area_m2=shear_area,material_id=link.genome.material_id,section=section.model_dump(mode="json"),
                root_bending_stress_pa=stress,tip_bending_m=bending,tip_shear_m=shear,tip_deflection_m=deflection,
                stress_limit_pa=stress_limit_pa,deflection_limit_m=deflection_limit_m,
                stress_margin_pa=stress_limit_pa-stress,deflection_margin_m=deflection_limit_m-deflection,
                passes=stress<=stress_limit_pa and deflection<=deflection_limit_m)


def structure_rows(policy,demo,force_n=100.,stress_limit_pa=1e6,deflection_limit_m=5e-6,
                   dynamic_limits=(10.,)*6,dt=.1,hold_s=2.,expected_split=None):
    arm = build_arm()
    sections = starting_sections()
    sections["forearm"] = replace(sections["forearm"],wall_thickness_m=.002)
    thin = build_arm(sections)
    designs = {}
    for change in (-.02,0.,.02):
        variant = _changed_forearm_length(arm,change)
        thin_variant = _changed_forearm_length(thin,change)
        thin_control = dict(design_sha256=_digest(thin_variant.model_dump(mode="json")),
                            structure=forearm_screen(thin_variant,force_n,stress_limit_pa,deflection_limit_m))
        designs[_digest(variant.model_dump(mode="json"))] = (
            forearm_screen(variant,force_n,stress_limit_pa,deflection_limit_m),thin_control)
    for row in settling_rows(policy,demo,dt,hold_s,expected_split=expected_split,dynamic_limits=dynamic_limits):
        screen,thin_control = designs[row["design_sha256"]]
        yield dict(schema="daedalus.embodiment_structure.v1",row_id=_digest([row["row_id"],screen,thin_control,"v1"]),
                   settling=row,forearm_structure=screen,thin_wall_static_only=thin_control,
                   combined_pass=screen["passes"] and row["settled_and_sampled_torque_pass"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("policy")
    parser.add_argument("demo")
    parser.add_argument("--tip-load-n",type=float,default=100.)
    parser.add_argument("--stress-limit-pa",type=float,default=1e6)
    parser.add_argument("--deflection-limit-m",type=float,default=5e-6)
    parser.add_argument("--dynamic-limits-nm",type=float,nargs=6,default=[10.]*6)
    parser.add_argument("--dt-s",type=float,default=.1)
    parser.add_argument("--hold-s",type=float,default=2.)
    parser.add_argument("--expect-split",choices=["development","held_out","negative_control"])
    args = parser.parse_args()
    try:
        for row in structure_rows(args.policy,args.demo,args.tip_load_n,args.stress_limit_pa,args.deflection_limit_m,
                                  args.dynamic_limits_nm,args.dt_s,args.hold_s,args.expect_split):
            print(json.dumps(row,sort_keys=True,allow_nan=False))
    except (ValueError,OSError) as exc:
        parser.error(str(exc))


if __name__=="__main__":
    main()
