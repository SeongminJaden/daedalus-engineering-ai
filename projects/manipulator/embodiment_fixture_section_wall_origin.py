"""Zero-origin transfer of the frozen support rating to the thin plant."""
from concurrent.futures import ProcessPoolExecutor
import json

from .embodiment_fixture_section_wall_calibration import measure, ref, summarize
from .embodiment_fixture_section_support_tolerance import check

SOURCE="92772380ce4c1cf61b5f021a24c2163fc6babcc179954a25ba7ca350fd496a28"
NOMINAL=2_006_225
EFFECTIVE=NOMINAL*9/10


def replay(indicated, *, actual=5.9):
    case=measure(actual,controller_wall_mm=indicated,velocity_phase=0.,support=EFFECTIVE)
    s=case["outcome"]["structure"]
    return dict(indicated_mm=indicated,metrics=summarize(case),mass_kg=s["mass_kg"],
                dimensions_mm=s["width_height_wall_mm"],inertia_kg_m2=s["principal_inertias_at_com_kg_m2"],
                stiffness_interval_nm_rad=(s["minimum_nm_rad"],s["maximum_nm_rad"]))


def compare(row,old):
    if any(old[key]!=row[key] for key in ("dimensions_mm","mass_kg","inertia_kg_m2")):
        raise ValueError("Physical plant differs between encoder origins")
    ratings=check({phase:r["stiffness_interval_nm_rad"] for phase,r in (("zero",row),("half",old))},NOMINAL,.1)
    if ratings["zero"]["passes"]!=row["metrics"]["displacement_passes"]:
        raise ValueError("Direct replay disagrees with stiffness interval")
    return dict(indicated_mm=row["indicated_mm"],ratings=ratings,zero=row,half=old)


def study():
    source=ref.frozen("embodiment-fixture-section-wall-pair-v1.json",SOURCE)
    with ProcessPoolExecutor(max_workers=2) as pool:
        rows=list(pool.map(replay,(5.88,5.90)))
    cases=[]
    for row in rows:
        old,=(c for c in source["cases"] if (c["actual_mm"],c["indicated_mm"])==(5.9,row["indicated_mm"]))
        cases.append(compare(row,old))
    return dict(schema="daedalus.fixture_section_wall_origin.v1",source_sha256=SOURCE,task_id=source["task_id"],
                actual_mm=5.9,budget_m=source["budget_m"],nominal_stiffness_nm_rad=NOMINAL,
                stiffness_after_loss_nm_rad=EFFECTIVE,half_metrics_displacement_support_nm_rad=source["support_nm_rad"],
                zero_metrics_displacement_support_nm_rad=EFFECTIVE,cases=cases,
                scope="Both rating verdicts apply across 0 to 10 percent shortfall. Displacement peaks "
                      "use the recorded support for each origin. Two discrete readings on one development plant.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
