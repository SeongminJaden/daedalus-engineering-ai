"""Equal-perimeter shelf tube alternatives at two walls, with matched rigid feedback."""
from concurrent.futures import ProcessPoolExecutor
import json
import math

from . import embodiment_cartesian_shelf_stress_attribution as attribution

wall = attribution.wall
SOURCE = ("embodiment-cartesian-shelf-stress-attribution-v1.json",
          "c7de121e771c209ec47b30ef172867b8c554b1a6f742f407eabc9d633431bc18")
OBJECTIVES = ("mass_kg","peak_requested_nm","peak_stress_pa","tip_displacement_m","worst_waypoint_error_m")


def evaluate(width,height,c,route):
    t = c["wall_mm"]
    bc = wall.base.retime.policy.learned.bc
    original = bc._changed_forearm_length(bc.build_arm(),c["forearm_delta_m"])
    arm = wall.section_arm(original,(width,height,t))
    sha = wall.digest(arm.model_dump(mode="json"))
    props = wall.structure.section(arm)
    ref = route["policies"][c["policy"]]
    dt = c["segment_s"]
    # Integer dimensions ensure identical analytic areas get identical mass scores.
    area_mm2 = width*height-(width-2*t)*(height-2*t)
    mass = area_mm2*1e-6*props["length_m"]*2700.
    baseline = width == 50
    if (not math.isclose(mass,props["mass_kg"],abs_tol=1e-14,rel_tol=0) or
        not math.isclose(mass,c["beam"]["mass_kg"],abs_tol=1e-14,rel_tol=0) or
        wall.digest(ref)!=c["reference_sha256"] or wall.digest(original.model_dump(mode="json"))!=c["base_design_sha256"]
        or (baseline and sha!=c["design_sha256"])):
        raise ValueError("Unmatched mass, arm or policy reference")
    runs = []
    for src in c["runs"] or []:
        hz = src["plant_hz"]
        if baseline:
            runs.append(src)
            continue
        fb = wall.base.replay(arm,ref,dt,hz,hold_acceleration=wall.structure.slowing.shelf.position.position_acceleration)
        struct = wall.structure.replay(arm,ref,dt,fb,props)
        wall.refinement.verify_peaks(struct)
        if fb["sites"][0]!=src["sites"][0]:
            raise ValueError("Changed starting pose")
        runs.append(dict(plant_hz=hz,sites=fb["sites"],passes_all=fb["passes_all"],failure=fb["failure"],
                         clipped_commands=fb["clipped_commands"],peaks=struct["peaks"],sample_count=len(struct["samples"]),
                         max_elbow_residual_nm=struct["max_elbow_residual_nm"],
                         peak_requested_nm=max(abs(x) for a in fb["commands"] for x in a["requested_nm"]),
                         structural_sha256=wall.digest(struct),feedback_sha256=wall.digest(fb)))
    return dict(shape_id=f"{width}x{height}x{t}",policy=c["policy"],record_id=c["record_id"],segment_s=dt,
                reference_sha256=c["reference_sha256"],paired_design_sha256=c["design_sha256"],design_sha256=sha,
                area_mm2=area_mm2,mass_kg=mass,beam=props,inertia_com_kg_m2=wall.link_inertia(arm.link("forearm"),2700.).tolist(),
                origin="pinned_wall_factorial" if baseline else "matched_replay",runs=runs if c["runs"] is not None else None)


def screen(cells):
    scores = {}
    for shape in sorted({c["shape_id"] for c in cells}):
        group = [c for c in cells if c["shape_id"]==shape]
        if len(group)!=2 or {c["policy"] for c in group}!={"teacher","clone"} or len({c["design_sha256"] for c in group})!=1:
            raise ValueError("Incomplete shape/policy pairing")
        if any(c["runs"] is None for c in group):
            scores[shape] = None
            continue
        if any(sorted(r["plant_hz"] for r in c["runs"])!=[400,800] for c in group):
            raise ValueError("Incomplete or duplicate integration rate")
        runs = [r for c in group for r in c["runs"]]
        if any(r["failure"] or not r["peaks"] or any(s["error_m"] is None for s in r["sites"]) for r in runs):
            scores[shape] = None
            continue
        scores[shape] = dict(mass_kg=group[0]["mass_kg"],peak_requested_nm=max(r["peak_requested_nm"] for r in runs),
                             peak_stress_pa=max(r["peaks"]["peak_stress_pa"]["peak_stress_pa"] for r in runs),
                             tip_displacement_m=max(r["peaks"]["tip_displacement_m"]["tip_displacement_m"] for r in runs),
                             worst_waypoint_error_m=max(s["error_m"] for r in runs for s in r["sites"][1:]))
    def front(keys):
        return [i for i,a in scores.items() if a and not any(
            b and all(b[k]<=a[k] for k in keys) and any(b[k]<a[k] for k in keys) for b in scores.values())]
    return dict(objectives_minimized=list(OBJECTIVES),worst_over_both_rates_and_policies=scores,
                nondominated=front(OBJECTIVES),mechanical_only_nondominated=front(OBJECTIVES[:-1]))


def study():
    load = wall.base.retime.policy.segments.load
    mechanism = load(*SOURCE)
    src = load(*attribution.SOURCE)
    routes = load(*wall.base.retime.SOURCE)
    if mechanism["sources"][attribution.SOURCE[0]]!=attribution.SOURCE[1] or src["sources"][wall.base.retime.SOURCE[0]]!=wall.base.retime.SOURCE[1]:
        raise ValueError("Changed source lineage")
    records = {r["record_id"]:r for r in routes["records"]}
    jobs = [(w,h,c,records[c["record_id"]]) for w,h in ((50,70),(40,80)) for c in src["cells"]
            if c["forearm_delta_m"]==.02 and c["wall_mm"] in (4,2)]
    with ProcessPoolExecutor(max_workers=4) as pool:
        futures = [pool.submit(evaluate,*j) for j in jobs]
        cells = [f.result() for f in futures]
    return dict(schema="daedalus.cartesian_shelf_shape_pareto.v1",sources={**src["sources"],SOURCE[0]:SOURCE[1],attribution.SOURCE[0]:attribution.SOURCE[1]},
                task_id=src["task_id"],split=src["split"],checkpoint_sha256=src["checkpoint_sha256"],teacher_sha256=src["teacher_sha256"],
                controller={k:src[k] for k in ("control_hz","kp","kd","phase","multiplier","payload_kg")},
                density_kg_m3=2700.,cells=cells,screen=screen(cells),
                scope="One previously examined shelf route, long arm, two frozen policy-specific references and durations. "
                      "Centerline and joints preserved. Counterfactual 40x80 envelope; packaging and mounts unassessed. "
                      "Unloaded matched rigid model, one-way beam sample peaks; no strength allowable, vibration or hardware verdict.")


if __name__=="__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
