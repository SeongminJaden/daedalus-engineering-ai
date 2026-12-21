"""Uniform angle-error certificate for static, shared-pose release discrimination."""
import json
import math

import numpy as np

from core.assembly import gravity_vector
from . import embodiment_behavior_clone_release_uncertainty as uncertainty

SOURCE=("embodiment-behavior-clone-release-uncertainty-v1.json",
        "c385a3e8f70a0d641fe20d03332a6c3cac34173c9adc27099a207dc0582e52c0")


def joint_lipschitz(arms, density, channels, masses, radius):
    """Bound change in each holding-torque difference per radian of joint-box radius.

    Static holding torque is a first partial of gravity potential. A point position
    is a sum of fixed segment vectors, each left-multiplied by its ancestor rotations.
    Differentiating a product with respect to a given joint replaces its sole rotation
    factor by its derivative. First and second derivatives of a unit-axis rotation
    have operator norm one. Thus each mixed second partial of potential contributed
    by a segment is at most |g| times its mass-weighted length, and vanishes unless
    both joint indices are ancestors. Sum over possible angle errors by triangle
    inequality. This holds at every angle along the interpolation to the true pose.
    """
    a,b=arms
    if a.joints!=b.joints or a.tool_offset_m!=b.tool_offset_m:
        raise ValueError("Requires identical chain geometry")
    indices={joint.name:i for i,joint in enumerate(a.actuated_joints())}
    ancestors=[]
    by_link={}
    for joint in a.ordered_joints():
        if joint.parent is not None:
            ancestors=by_link[joint.parent].copy()
        else:
            ancestors=[]
        # Origin translation precedes this joint's rotation.
        ancestors.append((tuple(name for name in (x[2] for x in ancestors) if name in indices),
                          np.linalg.norm(joint.origin_transform()[:3,3]),joint.name))
        if joint.name in indices and joint.type.value!="revolute":
            raise ValueError("Only fixed and revolute joints supported")
        by_link[joint.child]=ancestors
    g=float(np.linalg.norm(gravity_vector()))
    bounds={name:0. for name in channels}
    def add(ancestor_names,weighted_length):
        for name in channels:
            if name in ancestor_names:
                bounds[name]+=g*weighted_length*len(ancestor_names)
    for link in a.links:
        other=b.link(link.name)
        if link.length_m!=other.length_m or not np.array_equal(link.com_local(),other.com_local()):
            raise ValueError("Different link lengths or mass centers")
        dm=abs(link.mass_kg(density)-other.mass_kg(density))
        chain=by_link[link.name]
        for names,length,_ in chain:
            add(names,dm*length)
        add(tuple(n for _,_,n in chain if n in indices),dm*np.linalg.norm(link.com_local()))
    # A shared pose cancels the common payload mass contribution at TCP. For
    # the local first-moment difference use its maximum Euclidean norm.
    dm=masses[1]-masses[0]
    tip=a.tip_link()
    chain=by_link[tip.name]
    for names,length,_ in chain:
        add(names,dm*length)
    add(tuple(n for _,_,n in chain if n in indices),
        dm*abs(tip.length_m+a.tool_offset_m)+2*masses[1]*math.sqrt(3)*radius)
    return {key:float(value*(1+1e-12)+1e-12) for key,value in bounds.items()}


def study():
    fb=uncertainty.angles.PAIR.envelope.fb
    upper=fb.dynamics.load(*SOURCE)
    exact=fb.dynamics.load(*uncertainty.SOURCE)
    if upper["source_sha256"]!=uncertainty.SOURCE[1]:
        raise ValueError("Different achieved-pose evidence")
    access=uncertainty.angles.PAIR.envelope.access
    arm=access.loaded.model.source.matched.inputs()[-2]
    arms=[access.tare.beam.section_arm(arm,(50,70,w)) for w in (2,3)]
    bounds=joint_lipschitz(arms,access.loaded.model.source.DENSITY,exact["channels"],
                           exact["mass_limits_kg"],exact["per_axis_center_radius_m"])
    cases={}
    for name,row in exact["actual"].items():
        prior=upper["cases"][name]
        if prior["exact_control"]["margin_nm"]!=row["margin_nm"] or prior["witness"]["nominal_q_rad"]!=row["q_rad"]:
            raise ValueError("Different achieved pose or exact-angle margin")
        weights=np.abs(np.asarray(row["projection_weights"]).reshape(-1,2))
        if weights.sum()>1+1e-13 or row["margin_nm"]<=0:
            raise ValueError("Invalid nominal certificate")
        lip=float(np.sum(weights*np.array(list(bounds.values()))))*(1+1e-12)+1e-12
        budget=row["margin_nm"]-1e-12
        # Round down to a whole microdegree and retain a strictly positive margin.
        degrees=math.floor(math.degrees(budget/lip)*1e6)/1e6
        residual=budget-lip*math.radians(degrees)
        if degrees<=0 or residual<=0:
            raise ValueError("No positive rounded separation certificate")
        cases[name]=dict(nominal_margin_nm=row["margin_nm"],projection_lipschitz_nm_per_rad=lip,
            certified_inclusive_per_joint_deg=degrees,remaining_margin_nm=residual,
            ambiguity_witness_per_joint_deg=prior["witness"]["ambiguity_witness_bound_deg"],
            witness_max_required_noise_nm=prior["witness"]["max_required_noise_nm"])
    return fb.bc.seal(dict(schema="daedalus.bc_release_guarantee.v1",uncertainty_sha256=SOURCE[1],
        exact_release_sha256=uncertainty.SOURCE[1],channels=exact["channels"],per_channel_lipschitz_nm_per_rad=bounds,
        mass_limits_kg=exact["mass_limits_kg"],center_half_width_m=exact["per_axis_center_radius_m"],
        per_reading_error_nm=exact["per_channel_error_nm"],cases=cases,
        scope="All per-joint directions independently at all three poses, with the same actual angles under "
              "both wall hypotheses. Bounds cover the entire angle box including the joint-travel subset. "
              "The nominal projection applies to all admissible fixed masses and centers. Derivative norm "
              "bounds apply globally to the modeled gravitational potential; each segment contributes only "
              "through its rotation ancestors. Positive remaining margin includes numerical padding. "
              "These sufficient radii and prior existence witnesses bracket the unknown ambiguity threshold."))


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
