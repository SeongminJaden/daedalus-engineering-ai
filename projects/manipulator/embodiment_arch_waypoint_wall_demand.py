"""Straight versus elbow detour under 2/3/4 mm hollow forearm walls.

Prescribed 4 mm reference joint states and clock are held fixed. The changed
wall changes rigid masses, inertia and section stiffness. At zero payload all
inertial/gravity beam loads and linear responses scale with common density.
CAD separately checks the two original straight overlap poses and the detour
minimum. Removing inward stock preserves all existing positive gaps at the same
sampled configurations. No inter-sample, motor or material acceptance follows.
"""
import json

import numpy as np
from . import embodiment_arch_waypoint_dynamic_demand as prior
from .embodiment_fixture_section_screen import section_arm

PARENT = ("embodiment-arch-waypoint-dynamic-demand-v1.json",
          "09c975251c66d7552daf3dbb037afa1fdefe6e650f1b1e6eb046c168574b0740")


def study():
    grid = prior.work.clearance.local.grid
    fixed = grid.fixed
    ref = fixed.load(*PARENT)
    route = fixed.load(*prior.work.SOURCE)
    straight_archive = fixed.load(prior.work.STRAIGHT, ref["sources"][prior.work.STRAIGHT])
    direct, = [r for r in straight_archive["cases"] if
               (r["target_sha256"],r["design_sha256"]) == (ref["target_sha256"], ref["design_sha256"])]
    if any(route[k] != ref[k] for k in ("seed_sha256", "via_sha256", "design_sha256", "target_sha256")):
        raise ValueError("Paired route identity changed")
    stock = fixed.bc._changed_forearm_length(fixed.bc.build_arm(), route["forearm_change_m"])
    stock.tool_offset_m += fixed.load(*grid.base.stock.SOURCE)["extension_local_x_m"]
    stock.link("base_column").genome.section.outer_height_m = route["height_mm"]/1000
    if fixed.bc._digest(stock.model_dump(mode="json")) != ref["design_sha256"]:
        raise ValueError("Reference arm differs")
    start, via, end = route["q_vertices"]
    controls = [(start, end, direct["samples"][i], "straight") for i in
                direct["levels"][-1]["nonadjacent"]["nonpositive_sample_indices"]]
    witness, = route["nonadjacent"]["witnesses"]
    leg, index = witness["leg_index"], witness["index"]
    controls.append((route["q_vertices"][leg], route["q_vertices"][leg+1],
                     route["legs"][leg][index], "detour"))
    kernel = grid.base.stock.cad.require_kernel()
    density = ref["density_kg_m3"]
    beam = prior.beam
    designs = []
    for wall in (2,3,4):
        arm = section_arm(stock, (50,70,wall))
        sha = fixed.bc._digest(arm.model_dump(mode="json"))
        if fixed.bc._digest(section_arm(arm,(50,70,4)).model_dump(mode="json")) != ref["design_sha256"]:
            raise ValueError("Intervention changed more than wall thickness")
        props = beam.section(arm)
        props["mass_kg"] = arm.link("forearm").mass_kg(density)
        elbow = next(i for i,j in enumerate(arm.actuated_joints()) if j.child == "forearm")
        checks = []
        for a,b,old,name in controls:
            t = old["fraction"]
            q = [(1-t)*x+t*y for x,y in zip(a,b,strict=True)]
            if fixed.bc._digest(q) != old["q_sha256"]:
                raise ValueError("CAD witness pose changed")
            pairs = grid.approach.contacts(arm, q, kernel)
            if wall == 4 and pairs != old["pairs"]:
                raise ValueError("CAD controls disagree")
            checks.append(dict(route=name, fraction=t, q_sha256=old["q_sha256"], pairs=pairs))
        cases = {}
        for name, reference in ref["cases"].items():
            rows = []
            for r in reference["samples"]:
                if wall == 4:
                    rows.append(r)
                    continue
                state = tuple(np.array(r[k]) for k in ("q_rad","qd_rad_s","qdd_rad_s2"))
                tau = beam.payload.base.inverse_dynamics(arm,*state,density)
                ratio = ref["beam_load_scale"]
                structural = beam.response(arm,props,state,0.,tau/ratio,elbow)
                rows.append(dict(**{k:r[k] for k in ("leg","index","time_s","q_rad","qd_rad_s","qdd_rad_s2")},
                                 torque_nm=tau.tolist(),max_abs_torque_nm=float(np.max(abs(tau))),
                                 **{k:structural[k]*ratio for k in
                                    ("peak_stress_pa","tip_displacement_m","elbow_projection_error_nm")}))
            peaks = {k:max(row[k] for row in rows) for k in prior.METRICS}
            cases[name] = dict(samples=rows,peaks=peaks)
        designs.append(dict(wall_mm=wall, design_sha256=sha, section=props, cases=cases, cad_witnesses=checks))
    return dict(schema="daedalus.arch_waypoint_wall_demand.v1", scope=__doc__,
                sources={**ref["sources"],PARENT[0]:PARENT[1]}, designs=designs,
                **{k:ref[k] for k in ("task","gate","checkpoint_file_sha256","seed_sha256","via_sha256",
                                      "target_sha256","leg_duration_s","total_duration_s","density_kg_m3",
                                      "joint_names","payload_kg","stock_controls")})


if __name__ == "__main__":
    print(json.dumps(study(), sort_keys=True, separators=(",",":"), allow_nan=False))
