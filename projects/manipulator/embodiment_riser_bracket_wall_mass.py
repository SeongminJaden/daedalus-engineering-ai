"""Hold the adapted mass target at the thinner-wall fit on the same thicker plant."""
import json
from . import embodiment_riser_bracket_wall as prior

PARENT = "embodiment-riser-bracket-wall-v1.json"
PARENT_SHA = "548946948e8dba084c38e1452d33e5e01c4ef1be8c23c5a6a90907742e1e7dc0"


def select_mass(live, archived, reference):
    if live != archived or (live["intervals"],live["last_sample_s"],live["update_index"],live["update_s"]) != (48,.5,49,49/96):
        raise ValueError("Pre-update history, fit or schedule differs from the thicker-wall control")
    return reference["rigid"]["fitted_mass_kg"]


def study():
    fixture = prior.estimator.previous.structure.tracking.adapter.prior.gravity.attachment.sampled.feedback.runner.fixture
    parent = fixture.load(PARENT,PARENT_SHA)
    target = parent["baseline"]["outcome"]
    control = parent["contrast"]["outcome"]
    live = prior.study(select_update_mass=lambda fit: select_mass(fit,parent["early_fit"],target))
    for key in ("command_sha256","sections","limits","original_support_nm_rad","baseline","forearm_mass_passes"):
        if live[key] != parent[key]:
            raise ValueError("Frozen wall contrast changed: "+key)
    if live["contrast"]["condition"] != parent["contrast"]["condition"] or live["early_fit"] != parent["early_fit"]:
        raise ValueError("Physical condition or observed estimate changed")
    treatment = live["contrast"]["outcome"]
    applied = treatment["rigid"].pop("fitted_mass_kg")
    if applied != target["rigid"]["fitted_mass_kg"]:
        raise ValueError("Applied mass does not match the archived reference")
    treatment["rigid"]["applied_update_mass_kg"] = applied
    treatment["rigid"]["measured_fit_kg"] = live["early_fit"]["mass_kg"]
    return dict(schema="daedalus.riser_bracket_wall_mass.v1",use="exploratory_fixed_estimate_intervention",
                parent_sha256=PARENT_SHA,command_sha256=live["command_sha256"],condition=live["contrast"]["condition"],
                limits=live["limits"],tracked_samples=live["tracked_samples"],forearm_mass_kg=live["sections"][1]["mass_kg"],
                update_evidence=live["early_fit"],applied_mass_source_wall_mm=5.94,
                reference_594=target,control_596=control,intervention_596=treatment,
                passes_all_including_mass=live["passes_all_including_mass"],
                scope="Same 5.96 mm plant, 5.94 mm torque geometry, 5.92 mm predictor and estimator geometry. "
                      "At the original update the frozen adoption ramp targets the archived 5.94 mm fit; "
                      "that value is retained in the hold. Predictor and torque controller consume the same adapted "
                      "mass. Full pre-update raw evidence digest and unmodified fit match the 5.96 mm control. "
                      "Subsequent observations may diverge. Single synthetic condition.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
