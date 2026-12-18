"""Uniform clamped forearm with a translational point mass at its free end."""
import json
import math

from scipy.optimize import brentq
from core.materials import get_material
from .embodiment_fixture_load import ROOT, load_spec
from .embodiment_fixture_wrench import DENSITY, frozen_arms


def first_mode(length, rigidity, linear_mass, tip_mass):
    if not all(math.isfinite(x) and x > 0 for x in (length, rigidity, linear_mass)) or not (
            math.isfinite(tip_mass) and tip_mass >= 0):
        raise ValueError("Invalid beam or tip mass")
    ratio = tip_mass/(linear_mass*length)
    def characteristic(x):
        return (1+math.cos(x)*math.cosh(x)
                +ratio*x*(math.cos(x)*math.sinh(x)-math.sin(x)*math.cosh(x)))
    # The first positive root lies below pi/2 for large tip masses and approaches
    # 1.875104... for the bare cantilever. The interval ends before the second root.
    beta = brentq(characteristic, 0, 2)
    frequency = beta**2 * math.sqrt(rigidity/linear_mass)/(2*math.pi*length**2)
    return dict(dimensionless_root=beta, frequency_hz=frequency)


def study():
    choice, arm = next((c,a) for role,c,a in frozen_arms() if role=="candidate")
    link = arm.link("forearm")
    props = link.genome.section_properties()
    modulus = get_material(link.genome.material_id).axial_modulus_pa()
    linear_mass = DENSITY*props.area_m2
    joints = arm.ordered_joints()
    start = next(i for i,j in enumerate(joints) if j.child==link.name)
    distal = {j.child:arm.link(j.child).mass_kg(DENSITY) for j in joints[start+1:]}
    payload = load_spec((ROOT/"embodiment-task-family-v1.json").read_bytes())["evaluator_only"]["physical_payload_kg"]
    scenarios = {}
    for name,m in (("bare",0.),("distal_links",sum(distal.values())),("distal_links_and_payload",sum(distal.values())+payload)):
        modes = {plane:first_mode(link.length_m,modulus*inertia,linear_mass,m)
                 for plane,inertia in (("deflection_y",props.i_x_m4),("deflection_z",props.i_y_m4))}
        scenarios[name]=dict(tip_mass_kg=m,modes=modes)
    return dict(schema="daedalus.fixture_bending_modes.v1",role="candidate",design_sha256=choice["design_sha256"],
                length_m=link.length_m, area_m2=props.area_m2, inertia_about_z_m4=props.i_x_m4,
                inertia_about_y_m4=props.i_y_m4, young_modulus_pa=modulus, linear_mass_kg_m=linear_mass,
                density_kg_m3=DENSITY, distal_link_masses_kg=distal, payload_kg=payload, scenarios=scenarios,
                scope="Linear uniform Euler–Bernoulli beam, perfectly clamped forearm root, free end with "
                      "specified translational point mass. Downstream masses are relocated to the tip. "
                      "Joint compliance, distributed distal inertia, offsets, damping and excitation are omitted. "
                      "Results are modeled frequencies, without measured resonance or response amplitude.")


if __name__ == "__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
