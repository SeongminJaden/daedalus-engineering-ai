"""Transfer the frozen three-update support rating to the low wall reading."""
from concurrent.futures import ProcessPoolExecutor
import json
import math

from .embodiment_fixture_section_station_transfer import SOURCE, ref
from .embodiment_fixture_section_ramp_wall import measure
from .embodiment_fixture_section_support_tolerance import check

DESIGN_SHA="14391d6a23cfeadd0aa7c79b7fc0bc206921afc807a5d714fb4c5e20123a3b8f"
NOMINAL=2_007_269
EFFECTIVE=NOMINAL*9/10


def simulate(phase):
    return measure(5.90,controller_wall_mm=5.88,velocity_phase=phase,support=EFFECTIVE,adoption_updates=3)


def study():
    design=ref.frozen("embodiment-fixture-section-adoption-design-v1.json",DESIGN_SHA)
    matrix=ref.frozen("embodiment-fixture-section-origin-matrix-v1.json",SOURCE)
    rated,=(r for r in design["schedules"] if r["updates"]==3)
    if math.ceil(rated["sizing"]["minimum_nominal_nm_rad"])!=NOMINAL:
        raise ValueError("Unexpected frozen three-update nominal rating")
    old,=(r for r in matrix["cases"] if (r["actual_mm"],r["indicated_mm"])==(5.90,5.88))
    cases=[]
    with ProcessPoolExecutor(max_workers=2) as pool:
        for phase,case in zip((0.,.5),pool.map(simulate,(0.,.5)),strict=True):
            key="half" if phase else "zero"
            four=old[key]
            outcome=case["outcome"]
            struct=outcome["structure"]
            run=outcome["run"]
            if list(case["plant_section_mm"])!=four["dimensions_mm"] or (struct and
                    (struct["mass_kg"]!=four["mass_kg"] or struct["principal_inertias_at_com_kg_m2"]!=four["inertia_kg_m2"])):
                raise ValueError("Physical section changed between schedules")
            bounds={"four":four["stiffness_interval_nm_rad"]}
            complete=run["status"]=="completed" and outcome["sample_count"]==768
            if complete and struct["finite_solution"]:
                bounds["three"]=(struct["minimum_nm_rad"],struct["maximum_nm_rad"])
            ratings=check(bounds,NOMINAL,.10)
            fit=run["fit"]
            if fit and fit["mass_kg"]!=four["metrics"]["estimated_mass_kg"]:
                raise ValueError("Estimated payload changed across schedules")
            cases.append(dict(velocity_phase=phase,three_updates=dict(run=run,peaks=case["peaks"],
                              sample_count=outcome["sample_count"],prefix_sha256=outcome["prefix_sha256"],
                              complete=complete,stiffness_interval_nm_rad=bounds.get("three")),
                              four_updates=four["metrics"],four_interval_nm_rad=bounds["four"],
                              rating_checks=ratings,three_peak_support_nm_rad=EFFECTIVE,
                              archived_four_peak_support_nm_rad=matrix[f"{key}_metrics_displacement_support_nm_rad"]))
    return dict(schema="daedalus.fixture_section_adoption_low.v1",source_sha256=[DESIGN_SHA,SOURCE],
                split="development",task_id=matrix["task_id"],actual_mm=5.90,indicated_mm=5.88,
                nominal_stiffness_nm_rad=NOMINAL,effective_stiffness_nm_rad=EFFECTIVE,budget_m=matrix["budget_m"],
                cases=cases,scope="Three-update peaks at the frozen rating after 10% loss. Four-update rating "
                      "verdicts use the full archived stiffness interval, while archived peak values retain their "
                      "original support. Four-update trajectory prefixes unavailable. Two synthetic development cases.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
