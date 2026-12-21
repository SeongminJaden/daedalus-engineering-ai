"""Physical forearm wall contrast with fixed bracket-aware controller models."""
import json

from . import embodiment_riser_bracket_estimator as estimator

PARENT = "embodiment-riser-bracket-phase-v1.json"
PARENT_SHA = "b52151f8d73578ef04c9f4ade9f8e4b777e013391caea650388a651e5b9b7907"


def study(*, select_update_mass=None, select_fit=None):
    comp = estimator.previous
    structure = comp.structure
    dyn = structure.tracking.adapter.prior
    fb = dyn.gravity.attachment.sampled.feedback
    fixture = fb.runner.fixture
    src = fixture.load(PARENT,PARENT_SHA)
    baseline = src["half"]
    bracket = fixture.load(dyn.gravity.PARENT,dyn.gravity.PARENT_SHA)["cases"]["nominal"]
    fit = {}
    def estimate(arm,history,phase):
        if phase != .5 or fit or arm.link("forearm").genome.section.wall_thickness_m != 5.92/1000:
            raise ValueError("Expected one half-step estimator update using the 5.92 mm wall")
        def known(model,q,v,a):
            return dyn.increment(model,q,v,a,bracket).sum(axis=0)
        def fit_at(origin):
            return estimator.fit_first(arm,history,intervals=48,velocity_phase=origin,known_torque=known)
        fit.update(fit_at(phase) if select_fit is None else select_fit(fit_at,history,phase))
        return fit if select_update_mass is None else dict(fit, mass_kg=select_update_mass(fit))
    def torque(arm,q,v):
        if arm.link("forearm").genome.section.wall_thickness_m != 5.94/1000:
            raise ValueError("Torque compensation geometry changed")
        return structure.tracking.adapter.bracket_terms(arm,q,v,bracket)
    live,beam = structure.evaluate(physical_wall_mm=5.96,torque_addition=torque,early_payload_fit=estimate)
    if (live["condition"] != dict(baseline["condition"],physical_wall_mm=5.96) or live["limits"] != src["limits"]
        or live["raw_spline_sha256"] != src["command_sha256"]):
        raise ValueError("Frozen inputs differ outside physical wall")
    _,_,base=next(t for t in fb.runner.cmds.qualification.frozen_arms() if t[0]=="candidate")
    sections = []
    for wall in (5.94,5.96):
        link = structure.beam.section_arm(base,(80,100,wall)).link("forearm")
        props = link.genome.section_properties()
        sections.append(dict(dimensions_mm=[80,100,wall],length_m=link.length_m,mass_kg=link.mass_kg(dyn.DENSITY),
                             area_m2=props.area_m2, i_x_m4=props.i_x_m4, i_y_m4=props.i_y_m4))
    case = comp.case(live,beam)
    # The augmented case scorer covers rigid and structural criteria; check the separate design mass cap too.
    mass_passes = [s["mass_kg"] <= live["limits"]["mass_cap_kg"] for s in sections]
    return dict(schema="daedalus.riser_bracket_wall.v1",parent_sha256=PARENT_SHA,command_sha256=live["raw_spline_sha256"],
                limits=live["limits"],baseline=baseline,contrast=dict(condition=live["condition"],outcome=case),
                density_kg_m3=dyn.DENSITY,sections=sections, forearm_mass_passes=mass_passes,
                passes_all_including_mass=mass_passes[1] and case["status"]=="pass",
                early_fit=fit,tracked_samples=beam["structural_samples"],original_support_nm_rad=beam["support_nm_rad"],
                scope="Same nominal bracket, point payload, gains, initial state and raw command; physical forearm "
                      "mass, inertia, beam area and bending moments of area follow the actual wall. "
                      "Torque geometry 5.94 mm; estimator and predictor geometry 5.92 mm. One synthetic paired condition.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
