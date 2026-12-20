"""Transfer the frozen thin-wall schedule designs to a matched 6.10 mm forearm."""
from concurrent.futures import ProcessPoolExecutor
import json
from .embodiment_fixture_section_design_selector import SOURCE,check,ref
from .embodiment_fixture_section_ramp_wall import measure

SELECTOR_SHA="8b30ad89841fe90cc27f266bc4b868fff44f255cd1feab64e42fa83179874772"
RATINGS={3:2_025_877,4:2_006_225}


def simulate(phase):
    return measure(6.10,matched_controller=True,velocity_phase=phase,support=RATINGS[3]*9/10,adoption_updates=3)


def study():
    selector=ref.frozen("embodiment-fixture-section-design-selector-v1.json",SELECTOR_SHA)
    matrix=ref.frozen("embodiment-fixture-section-origin-matrix-v1.json",SOURCE)
    if {r["updates"]:r["nominal_stiffness_nm_rad"] for r in selector["designs"]}!=RATINGS:
        raise ValueError("Frozen schedule ratings differ")
    old,=(r for r in matrix["cases"] if r["actual_mm"]==r["indicated_mm"]==6.10)
    cases=[]
    with ProcessPoolExecutor(max_workers=2) as pool:
        for phase,result in zip((0.,.5),pool.map(simulate,(0.,.5)),strict=True):
            key="half" if phase else "zero"
            control=old[key]
            out=result["outcome"]
            run=out["run"]
            struct=out["structure"]
            if list(result["plant_section_mm"])!=control["dimensions_mm"] or (struct and
                (struct["mass_kg"]!=control["mass_kg"] or struct["principal_inertias_at_com_kg_m2"]!=control["inertia_kg_m2"])):
                raise ValueError("Plant geometry or mass properties differ")
            fit=run["fit"]
            if fit and fit["mass_kg"]!=control["metrics"]["estimated_mass_kg"]:
                raise ValueError("Payload estimate differs")
            complete=run["status"]=="completed" and out["sample_count"]==768
            rating=None
            if complete and struct["finite_solution"]:
                rating=check({"three":(struct["minimum_nm_rad"],struct["maximum_nm_rad"])},RATINGS[3],.10)["three"]
            cases.append(dict(velocity_phase=phase,three_updates=dict(run=run,rating=rating,peaks=result["peaks"],
                              required_stiffness_nm_rad=struct["minimum_nm_rad"] if complete else None,
                              prefix_sha256=out["prefix_sha256"],sample_count=out["sample_count"]),
                              four_updates=control["metrics"],four_update_rating=check({"four":control["stiffness_interval_nm_rad"]},
                              RATINGS[4],.10)["four"],archived_four_peak_support_nm_rad=matrix[f"{key}_metrics_displacement_support_nm_rad"],
                              estimated_mass_verified=bool(fit),prefix_equality_verified=False))
    return dict(schema="daedalus.fixture_section_design_thick.v1",split="development",task_id="panel_rows-01",
                source_sha256=[SELECTOR_SHA,SOURCE],plant_section_mm=[80,100,6.10],indicated_mm=6.10,
                nominal_stiffness_nm_rad={str(k):v for k,v in RATINGS.items()},three_peak_support_nm_rad=RATINGS[3]*9/10,
                budget_m=matrix["budget_m"],cases=cases,scope="The two nominal ratings were sized on the 5.90 mm plant. "
                      "Check 0–10% stiffness loss on a matched 6.10 mm plant. Archived four-update peaks use their "
                      "labeled support; the interval screen applies its frozen rating. State prefix hashes unavailable "
                      "for four-update controls. One-way sampled structural estimates.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
