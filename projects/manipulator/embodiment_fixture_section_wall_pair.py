"""Size a common support for six discrete actual and indicated wall combinations."""
from concurrent.futures import ProcessPoolExecutor
import json

from .embodiment_fixture_section_wall_error import CALIBRATION_SHA, measure, ref, summarize
from .embodiment_fixture_section_support_tolerance import screen

THIN_SHA="6529668ff5dc97df9fb881362b43eeb7215cb7bc0fcb28db272eec920a3e65f0"
CELLS=((6.10,6.08),(6.10,6.12),(5.90,5.88),(5.90,5.90),(5.90,5.92),(6.10,6.10))


def simulate(cell):
    actual,indicated=cell
    case=measure(actual,controller_wall_mm=indicated)
    struct=case["outcome"]["structure"]
    return dict(actual_mm=actual,indicated_mm=indicated,metrics=summarize(case),
                dimensions_mm=struct["width_height_wall_mm"],mass_kg=struct["mass_kg"],
                inertia_kg_m2=struct["principal_inertias_at_com_kg_m2"],
                stiffness_interval_nm_rad=(struct["minimum_nm_rad"],struct["maximum_nm_rad"]))


def study():
    thin=ref.frozen("embodiment-fixture-section-wall-error-v1.json",THIN_SHA)
    exact=ref.frozen("embodiment-fixture-section-wall-calibration-v1.json",CALIBRATION_SHA)
    plants={r["plant_section_mm"][-1]:r for r in exact["cases"]}
    archived={(5.90,r["controller_wall_mm"]):r["metrics"] for r in thin["cases"]}
    archived.update({(actual,actual):r["calibrated"] for actual,r in plants.items()})
    with ProcessPoolExecutor(max_workers=2) as pool:
        cases=list(pool.map(simulate,CELLS))
    bounds={}
    for c in cases:
        actual,indicated=c["actual_mm"],c["indicated_mm"]
        base=plants[actual]
        if (c["dimensions_mm"]!=base["plant_section_mm"] or c["mass_kg"]!=base["mass_kg"] or
                c["inertia_kg_m2"]!=base["inertia_kg_m2"]):
            raise ValueError("Actual plant mass properties differ")
        key=(actual,indicated)
        if key in archived and json.loads(json.dumps(c["metrics"]))!=archived[key]:
            raise ValueError("Existing rigid or structural result differs")
        c["verified_prior_metrics"]=key in archived
        bounds[f"{actual:.2f}/{indicated:.2f}"]=c["stiffness_interval_nm_rad"]
    sizing=screen(bounds,2e6,.10)
    return dict(schema="daedalus.fixture_section_wall_pair.v1",source_sha256=[THIN_SHA,CALIBRATION_SHA],
                task_id=exact["task_id"],velocity_phase=exact["velocity_phase"],budget_m=exact["budget_m"],
                support_nm_rad=exact["support_nm_rad"],cases=cases,sizing=sizing,
                scope="Two actual walls, each with three indicated readings; fixed four-update ramp. "
                      "Four earlier trajectories replayed to recover both stiffness bounds. One-way sampled "
                      "structural estimates. A nominal support may lose up to 10% stiffness.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
