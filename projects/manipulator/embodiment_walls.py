"""Matched forearm wall stock under the return motion and a separate static tip load."""
import argparse
from dataclasses import replace
import json

from physics.dynamics.inertia import link_inertia
from .arm import build_arm,starting_sections
from .embodiment_pilot import _digest
from .embodiment_settling import settling_rows
from .embodiment_structure import forearm_screen
from .startup_torque import _changed_forearm_length


def wall_rows(policy,demo,dt=.1,hold_s=2.,dynamic_limits=(10.,)*6,expected_split=None):
    for wall_mm in (2,3,4):
        sections = starting_sections()
        sections["forearm"] = replace(sections["forearm"],wall_thickness_m=wall_mm/1000)
        reference = build_arm(sections)
        models = {}
        for delta in (-.02,0.,.02):
            arm = _changed_forearm_length(reference,delta)
            models[_digest(arm.model_dump(mode="json"))] = arm
        for motion in settling_rows(policy,demo,dt,hold_s,dynamic_limits=dynamic_limits,reference_arm=reference,expected_split=expected_split):
            arm = models[motion["design_sha256"]]
            link = arm.link("forearm")
            structure = forearm_screen(arm,100.,1e6,5e-6)
            yield dict(schema="daedalus.matched_forearm_walls.v1",row_id=_digest(["wall.v1",motion["row_id"],structure]),
                       density_kg_m3=2700.,design_sha256=motion["design_sha256"],wall_mm=wall_mm,forearm_mass_kg=link.mass_kg(2700.),
                       forearm_com_inertia_kg_m2=link_inertia(link,2700.).tolist(),motion=motion,structure=structure,
                       combined_pass=motion["settled_and_sampled_torque_pass"] and structure["passes"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("policy")
    parser.add_argument("demo")
    parser.add_argument("--dt-s",type=float,default=.1)
    parser.add_argument("--hold-s",type=float,default=2.)
    parser.add_argument("--dynamic-limits-nm",type=float,nargs=6,default=[10.]*6)
    parser.add_argument("--expect-split",choices=["development","held_out","negative_control"])
    args = parser.parse_args()
    try:
        for row in wall_rows(args.policy,args.demo,args.dt_s,args.hold_s,args.dynamic_limits_nm,args.expect_split):
            print(json.dumps(row,sort_keys=True,allow_nan=False))
    except (ValueError,OSError) as exc:
        parser.error(str(exc))


if __name__=="__main__":
    main()
