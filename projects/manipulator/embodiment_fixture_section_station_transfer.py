"""Replay two locked station 01 conditions on the second development target."""
from concurrent.futures import ProcessPoolExecutor
import json

from .embodiment_fixture_section_wall_origin import EFFECTIVE, NOMINAL, check, ref
from .embodiment_fixture_section_ramp_wall import measure

SOURCE="6d13c7776c8a35d72455d4537bd31a8871588fd0e66b095eff625b481e378b21"
TASK="panel_rows-02"
CELLS=((5.88,.5),(5.92,0.))


def transfer(cell):
    indicated,phase=cell
    return measure(5.90,controller_wall_mm=indicated,velocity_phase=phase,support=EFFECTIVE,task_id=TASK)


def assess(case,prior):
    outcome=case["outcome"]
    run=outcome["run"]
    s=outcome["structure"]
    if list(case["plant_section_mm"])!=prior["dimensions_mm"] or (s is not None and
        (s["mass_kg"]!=prior["mass_kg"] or s["principal_inertias_at_com_kg_m2"]!=prior["inertia_kg_m2"])):
        raise ValueError("Different plant in station comparison")
    complete=run["status"]=="completed" and outcome["sample_count"]==768
    rating=None
    if complete and s["finite_solution"]:
        rating=check({"support":(s["minimum_nm_rad"],s["maximum_nm_rad"])},NOMINAL,.1)["support"]
        if rating["passes"]!=(case["peaks"]["displacement_m"]["displacement_m"]<=1e-6 and
                              (s["maximum_nm_rad"] is None or NOMINAL<=s["maximum_nm_rad"])):
            raise ValueError("Direct displacement and interval disagree")
    return dict(task_sha256=outcome["task_sha256"],status=run["status"],sample_count=outcome["sample_count"],
                prefix_sha256=outcome["prefix_sha256"],fit=run["fit"],terminal=run["at_4s"],dwell=run["criterion"],
                transfer_rms_m=run["transfer_position_rms_m"],clip_counts=run["clip_counts"],peaks=case["peaks"],
                required_stiffness_nm_rad=s["minimum_nm_rad"] if complete else None,
                full_support_check=rating,completed=complete)


def study():
    archive=ref.frozen("embodiment-fixture-section-origin-matrix-v1.json",SOURCE)
    if (archive["task_id"],archive["nominal_stiffness_nm_rad"])!=("panel_rows-01",NOMINAL):
        raise ValueError("Unexpected frozen protocol")
    cases=[]
    with ProcessPoolExecutor(max_workers=2) as pool:
        for (indicated,phase),result in zip(CELLS,pool.map(transfer,CELLS),strict=True):
            old,=(r for r in archive["cases"] if (r["actual_mm"],r["indicated_mm"])==(5.9,indicated))
            key="half" if phase else "zero"
            cases.append(dict(actual_mm=5.9,indicated_mm=indicated,velocity_phase=phase,
                              station01=old[key]["metrics"],station01_rating=old["ratings"][key],
                              station01_peak_support_nm_rad=archive[f"{key}_metrics_displacement_support_nm_rad"],
                              station02=assess(result,old[key])))
    return dict(schema="daedalus.fixture_section_station_transfer.v1",source_sha256=SOURCE,
                split="development",target_task_id=TASK,nominal_stiffness_nm_rad=NOMINAL,
                station02_peak_support_nm_rad=EFFECTIVE,budget_m=archive["budget_m"],cases=cases,
                scope="Two locked development conditions. Rigid dwell and equivalent-static sampled displacement "
                      "are distinct. Station 01 peak supports are labeled separately. No reserved target replay.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
