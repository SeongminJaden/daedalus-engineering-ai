"""Physical forearm geometry in the payload estimator alone on the thicker riser plant."""
import json
from . import embodiment_riser_bracket_wall_mass as fixed

PARENT = "embodiment-riser-bracket-wall-mass-v1.json"
PARENT_SHA = "41eb045c4289668b16a95a9d8c7e1639ae100fbc2a036de7f8d4123ed1627229"


def check_history(fit, control):
    keys = ("raw_history_sha256","first_sample_s","last_sample_s","intervals","update_index","update_s")
    if any(fit[k] != control[k] for k in keys) or (fit["intervals"],fit["last_sample_s"],fit["update_index"])!=(48,.5,49):
        raise ValueError("Causal observation history or fit schedule changed")


def study(*, select_fit=None):
    estimator = fixed.prior.estimator
    comp = estimator.previous
    structure = comp.structure
    dyn = structure.tracking.adapter.prior
    fixture = dyn.gravity.attachment.sampled.feedback.runner.fixture
    parent = fixture.load(PARENT,PARENT_SHA)
    bracket = fixture.load(dyn.gravity.PARENT,dyn.gravity.PARENT_SHA)["cases"]["nominal"]
    fit = {}
    def estimate(model,history,phase):
        if fit or phase != .5 or model.link("forearm").genome.section.wall_thickness_m!=5.92/1000:
            raise ValueError("Unexpected fit, sensor phase or nominal geometry")
        fitted_model=structure.beam.section_arm(model,(80,100,5.96))
        def known(arm,q,v,a):
            return dyn.increment(arm,q,v,a,bracket).sum(axis=0)
        def fit_at(origin):
            return estimator.fit_first(fitted_model,history,intervals=48,velocity_phase=origin,known_torque=known)
        fit.update(fit_at(phase) if select_fit is None else select_fit(fit_at,history,phase))
        check_history(fit,parent["update_evidence"])
        return fit
    def torque(model,q,v):
        if model.link("forearm").genome.section.wall_thickness_m!=5.94/1000:
            raise ValueError("Torque model geometry changed")
        return structure.tracking.adapter.bracket_terms(model,q,v,bracket)
    live,beam=structure.evaluate(physical_wall_mm=5.96,torque_addition=torque,early_payload_fit=estimate)
    if (live["condition"]!=parent["condition"] or live["raw_spline_sha256"]!=parent["command_sha256"]
        or live["limits"]!=parent["limits"] or beam["structural_samples"]!=parent["tracked_samples"]):
        raise ValueError("Frozen plant, reference or limits changed")
    cases={"original_fit":parent["control_596"],"fixed_reference_mass":parent["intervention_596"],
           "physical_geometry_fit":comp.case(live,beam)}
    signed_y={k:case["rigid"]["endpoint"]["position_base_m"][1] if case["rigid"]["endpoint"] else None for k,case in cases.items()}
    return dict(schema="daedalus.riser_bracket_wall_estimator.v1",use="exploratory_estimator_geometry_intervention",
                parent_sha256=PARENT_SHA,command_sha256=live["raw_spline_sha256"], limits=live["limits"],
                model_walls_mm=dict(plant=5.96,structure=5.96,torque=5.94,predictor=5.92,estimator=5.96),
                physical_payload_kg=live["physical_payload_kg"],bracket_kg=live["bracket_kg"],forearm_mass_kg=parent["forearm_mass_kg"],
                fit=fit,original_fit=parent["update_evidence"],signed_terminal_y_base_m=signed_y,
                cases=cases,structural_samples=beam["structural_samples"],
                passes_all_including_mass=cases["physical_geometry_fit"]["status"]=="pass" and parent["forearm_mass_kg"]<=live["limits"]["mass_cap_kg"],
                scope="The 5.96 mm section is supplied only inside the causal early payload fit. Both predictor and "
                      "torque controller adopt its result on the frozen schedule. Single simulated condition with "
                      "known physical wall; other hardware and encoder errors are unassessed.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
