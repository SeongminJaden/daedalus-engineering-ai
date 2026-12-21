"""Matched joint mass, first-moment and angle fits on the two achieved triples."""
import json
from . import embodiment_behavior_clone_encoder_bias as bias

SOURCE=("embodiment-behavior-clone-encoder-bias-v1.json",
        "658d5d5eb70dc1f977d5fbd64aa391929b59159a640e66287a122e0210c38fb9")


def study():
    env=bias.independent.shared.uncertainty.angles.PAIR.envelope
    load=env.fb.dynamics.load
    fixed=load(*SOURCE)
    exact=load(*bias.independent.shared.uncertainty.SOURCE)
    if fixed["exact_source_sha256"]!=bias.independent.shared.uncertainty.SOURCE[1]:
        raise ValueError("Different release pose sources")
    original=env.access.loaded.model.source.matched.inputs()[-2]
    arms=[env.access.tare.beam.section_arm(original,(50,70,w)) for w in (2,3)]
    cases={}
    for name,row in exact["actual"].items():
        def fit(pose_dependent):
            return bias.search(arms,env.access.loaded.model.source.DENSITY,exact["channels"],row,
                               2*exact["per_channel_error_nm"],pose_dependent=pose_dependent)
        constant=fit(False)
        if constant!=fixed["cases"][name]["fixed_bias_search"]:
            raise ValueError("Fixed-mode replay differs from prior archive")
        varying=fit(True)
        comparison=None
        if constant["status"]==varying["status"]=="overlap":
            comparison=constant["minimum_tested_witness_radius_deg"]-varying["minimum_tested_witness_radius_deg"]
        cases[name]=dict(exact_margin_nm=row["margin_nm"],fixed=constant,pose_dependent=varying,
            fixed_minus_pose_dependent_witness_deg=comparison,
            earlier_frozen_load_pose_dependent_deg=fixed["cases"][name]["independent_witness_radius_deg"],
            inherited_sufficient_radius_deg=fixed["cases"][name]["inherited_sufficient_radius_deg"])
    return env.fb.bc.seal(dict(schema="daedalus.bc_matched_bias.v1", fixed_source_sha256=SOURCE[1],
        exact_release_sha256=fixed["exact_source_sha256"],mass_limits_kg=exact["mass_limits_kg"],
        center_half_width_m=exact["per_axis_center_radius_m"],per_channel_error_nm=exact["per_channel_error_nm"],
        search_bound_deg=bias.SEARCH_DEG,max_linear_proposals=bias.MAX_STEPS,cases=cases,
        scope="Both searches jointly fit one mass and one fixed tool-frame first moment per wall to all six "
              "readings. Same initialization, limits, five-proposal budget, max-angle objective and first "
              "nonlinear overlap stopping rule. Only the number of distinct angle vectors per wall changes "
              "from one to three. Witness radii are feasible upper bounds, not global minima; unresolved "
              "searches do not establish separation."))


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
