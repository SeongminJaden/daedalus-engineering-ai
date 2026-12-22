"""Separate section-property and effective-load contributions at matched peak events."""
import json

import numpy as np

from . import embodiment_cartesian_shelf_wall_factorial as factorial

wall = factorial.wall
SOURCE = ("embodiment-cartesian-shelf-wall-factorial-v1.json",
          "727620e532c8b5b7d427b9837b3f128babc8f8cfb79dd6b2f7930b7a265586ae")
TERMS = ("axial", "bending_about_y", "bending_about_z")


def stress(section, load):
    """Absolute normal-stress contributions at the largest-magnitude corner."""
    area, zy, zz = (section[k] for k in ("area_m2","modulus_y_m3","modulus_z_m3"))
    terms = dict(zip(TERMS,(abs(load["force_n"][0])/area,abs(load["moment_nm"][1])/zy,
                            abs(load["moment_nm"][2])/zz),strict=True))
    return {**terms,"total":sum(terms.values())}


def compare(baseline, changed):
    if (baseline["time_s"],baseline["side"]) != (changed["time_s"],changed["side"]):
        raise ValueError("Peak event time or side differs")
    table = {key:stress(section["section"],load["load"]) for key,section,load in (
        ("baseline",baseline,baseline),("section_only",changed,baseline),
        ("load_only",baseline,changed),("both",changed,changed))}
    effects = {}
    for term in (*TERMS,"total"):
        old, section_only, load_only, both = (table[k][term] for k in ("baseline","section_only","load_only","both"))
        effects[term] = dict(actual_change_pa=both-old,
                             section_pa=((section_only-old)+(both-load_only))/2,
                             effective_load_pa=((load_only-old)+(both-section_only))/2,
                             cross_difference_pa=both-section_only-load_only+old)
    return dict(baseline_wall_mm=baseline["wall_mm"],changed_wall_mm=changed["wall_mm"],
                stress_components_pa=table,effects=effects)


def witness(cell, run):
    bc = wall.base.retime.policy.learned.bc
    arm = wall.section_arm(bc._changed_forearm_length(bc.build_arm(),cell["forearm_delta_m"]),(50,70,cell["wall_mm"]))
    if wall.digest(arm.model_dump(mode="json")) != cell["design_sha256"]:
        raise ValueError("Changed geometry")
    peak = run["peaks"]["peak_stress_pa"]
    q,v,a = (np.array(peak[k]) for k in ("q_rad","qd_rad_s","qdd_rad_s2"))
    torque = np.array(peak["applied_nm"])
    np.testing.assert_allclose(wall.base.fb.forward_dynamics(arm,q,v,torque,2700.),a,atol=1e-11,rtol=0)
    root = wall.structure.structure.wrench(arm,q,v,a,0.,[0.,0.,0.])
    elbow = next(i for i,j in enumerate(arm.actuated_joints()) if j.child=="forearm")
    if abs(torque[elbow]-root["projected_elbow_output_nm"])>1e-8:
        raise ValueError("Root wrench disagrees with applied torque")
    load = dict(force_n=root["effective_force_n"],moment_nm=root["effective_moment_nm"])
    link = arm.link("forearm")
    s = link.genome.section
    props = link.genome.section_properties()
    section = dict(area_m2=props.area_m2,modulus_y_m3=2*props.i_y_m4/s.outer_width_m,
                   modulus_z_m3=2*props.i_x_m4/s.outer_height_m)
    if abs(stress(section,load)["total"]-peak["peak_stress_pa"]) > 1e-7:
        raise ValueError("Section response differs from archived peak")
    return dict(wall_mm=cell["wall_mm"],design_sha256=cell["design_sha256"],peak_sha256=wall.digest(peak),
                structural_sha256=run["structural_sha256"],feedback_sha256=run["feedback_sha256"],
                time_s=peak["time_s"],side=peak["side"],section=section,load=load,sites=run["sites"])


def study():
    src = wall.base.retime.policy.segments.load(*SOURCE)
    groups = []
    for delta in (-.02,.02):
        for policy in ("teacher","clone"):
            cells = {c["wall_mm"]:c for c in src["cells"] if (c["forearm_delta_m"],c["policy"])==(delta,policy)}
            baseline = cells[4]
            for hz in (400,800):
                rows = []
                for t in (4,3,2):
                    c = cells[t]
                    if any(c[k]!=baseline[k] for k in ("reference_sha256","task_id","record_id","segment_s")):
                        raise ValueError("Unmatched route or duration")
                    runs = c["runs"]
                    run = next(r for r in runs if r["plant_hz"]==hz) if runs is not None else None
                    rows.append(witness(c,run) if run and not run["failure"] and run["peaks"] else None)
                comparisons = [compare(rows[0],r) if rows[0] and r else None for r in rows[1:]]
                groups.append(dict(forearm_delta_m=delta,policy=policy,plant_hz=hz,segment_s=baseline["segment_s"],
                                   record_id=baseline["record_id"],reference_sha256=baseline["reference_sha256"],
                                   walls_mm=[4,3,2],witnesses=rows,comparisons=comparisons))
    return dict(schema="daedalus.cartesian_shelf_stress_attribution.v1",sources={**src["sources"],SOURCE[0]:SOURCE[1]},
                task_id=src["task_id"],split=src["split"],groups=groups,
                scope="Local axial and biaxial clamped-root normal stress at the same sampled event. Counterfactual section/load substitutions "
                      "use local-frame wrenches. Effects average both substitution orders, sharing the cross difference equally. "
                      "Wrench change includes mass, inertia and tracked-state changes. Crossed cells are algebraic, not new plant simulations or global maxima. No strength allowable.")


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
