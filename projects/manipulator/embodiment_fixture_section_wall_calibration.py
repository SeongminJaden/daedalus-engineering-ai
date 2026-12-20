"""Known-wall geometry control on the two frozen manufacturing endpoint plants."""
from concurrent.futures import ProcessPoolExecutor
import json

from .embodiment_fixture_section_ramp_wall import NOMINAL, SUPPORT, measure, ref


WALL_SHA = "37644173c51610af2fd040bfe35f7ff45fbe57700996f59f16695af6e32437c3"


def calibrated(wall):
    return measure(wall, matched_controller=True)


def summarize(case):
    outcome=case["outcome"]
    run=outcome["run"]
    return dict(status=run["status"], sample_count=outcome["sample_count"], clip_counts=run["clip_counts"],
                estimated_mass_kg=run["fit"]["mass_kg"], transfer_rms_m=run["transfer_position_rms_m"],
                terminal=run["at_4s"], dwell=run["criterion"], peaks=case["peaks"],
                required_stiffness_nm_rad=outcome["structure"]["minimum_nm_rad"],
                displacement_passes=case["peaks"]["displacement_m"]["displacement_m"]<=1e-6)


def study():
    before=ref.frozen("embodiment-fixture-section-ramp-wall-v1.json",WALL_SHA)
    fixed={row["plant_section_mm"][-1]:row for row in before["cases"]}
    with ProcessPoolExecutor(max_workers=2) as pool:
        runs=list(pool.map(calibrated,(5.9,6.1)))
    cases=[]
    for after in runs:
        dims=list(after["plant_section_mm"])
        wall=dims[-1]
        base=fixed[wall]
        old,new=base["outcome"],after["outcome"]
        for key in ("width_height_wall_mm","mass_kg","principal_inertias_at_com_kg_m2"):
            if new["structure"][key]!=old["structure"][key]:
                raise ValueError("Endpoint mass properties changed across calibration")
        if dims!=new["run"]["width_height_wall_mm"] or new["task_sha256"]!=old["task_sha256"]:
            raise ValueError("Endpoint plant geometry or task changed")
        cases.append(dict(plant_section_mm=dims, calibrated_controller_section_mm=dims,
                          mass_kg=new["structure"]["mass_kg"],inertia_kg_m2=new["structure"]["principal_inertias_at_com_kg_m2"],
                          fixed=summarize(base),calibrated=summarize(after)))
    return dict(schema="daedalus.fixture_section_wall_calibration.v1",source_sha256=WALL_SHA,
                task_id=before["task_id"],velocity_phase=before["velocity_phase"],budget_m=before["budget_m"],
                support_nm_rad=SUPPORT,fixed_controller_section_mm=NOMINAL,cases=cases,
                scope="Exact plant wall supplied to the predictor, torque model and payload estimator at startup. "
                      "Two simulated endpoints. Rigid dwell and one-way structural response are assessed separately.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
