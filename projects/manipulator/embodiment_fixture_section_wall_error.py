"""Two explicit wall-reading errors on an unchanged 5.9 mm rigid plant and beam."""
from concurrent.futures import ProcessPoolExecutor
import json

from .embodiment_fixture_section_wall_calibration import measure, ref, summarize

CALIBRATION_SHA = "9c2e62455aeda50d55bad7282ac1f545a96433049205aa949adb204e4eb88761"
ACTUAL = 5.9


def simulate(controller_wall):
    return measure(ACTUAL,controller_wall_mm=controller_wall)


def study():
    old=ref.frozen("embodiment-fixture-section-wall-calibration-v1.json",CALIBRATION_SHA)
    base,=(c for c in old["cases"] if c["plant_section_mm"][-1]==ACTUAL)
    walls=(5.88,5.92)
    rows=[]
    with ProcessPoolExecutor(max_workers=2) as pool:
        for supplied,case in zip(walls,pool.map(simulate,walls),strict=True):
            structure=case["outcome"]["structure"]
            if (list(case["plant_section_mm"])!=base["plant_section_mm"] or
                structure["mass_kg"]!=base["mass_kg"] or
                structure["principal_inertias_at_com_kg_m2"]!=base["inertia_kg_m2"] or
                structure["width_height_wall_mm"]!=base["plant_section_mm"]):
                raise ValueError("Incorrect actual plant or beam geometry")
            rows.append(dict(controller_wall_mm=supplied,metrics=summarize(case)))
    return dict(schema="daedalus.fixture_section_wall_error.v1",source_sha256=CALIBRATION_SHA,
                task_id=old["task_id"],velocity_phase=old["velocity_phase"],support_nm_rad=old["support_nm_rad"],
                budget_m=old["budget_m"],plant_section_mm=base["plant_section_mm"],mass_kg=base["mass_kg"],
                principal_inertias_at_com_kg_m2=base["inertia_kg_m2"],cases=rows,
                exact_control=dict(controller_wall_mm=ACTUAL,metrics=base["calibrated"]),
                nominal_control=dict(controller_wall_mm=6.,metrics=base["fixed"]),
                scope="Two discrete indicated wall errors applied to the torque model, predictor and estimator. "
                      "One fixed plant, development task and grid origin. One-way sampled structural model.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
