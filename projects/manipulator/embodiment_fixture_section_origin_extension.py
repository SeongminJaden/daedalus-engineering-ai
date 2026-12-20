"""Two additional zero-origin wall readings at the frozen nominal support rating."""
from concurrent.futures import ProcessPoolExecutor
import json

from .embodiment_fixture_section_wall_origin import SOURCE, NOMINAL, EFFECTIVE, compare, ref, replay

CELLS=((5.90,5.92),(6.10,6.10))


def simulate(cell):
    actual,indicated=cell
    return replay(indicated,actual=actual)


def study():
    old=ref.frozen("embodiment-fixture-section-wall-pair-v1.json",SOURCE)
    with ProcessPoolExecutor(max_workers=2) as pool:
        rows=list(pool.map(simulate,CELLS))
    cases=[]
    for (actual,indicated),row in zip(CELLS,rows,strict=True):
        half,=(c for c in old["cases"] if (c["actual_mm"],c["indicated_mm"])==(actual,indicated))
        cases.append(dict(actual_mm=actual,**compare(row,half)))
    return dict(schema="daedalus.fixture_section_origin_extension.v1",source_sha256=SOURCE,
                task_id=old["task_id"],budget_m=old["budget_m"],nominal_stiffness_nm_rad=NOMINAL,
                stiffness_after_loss_nm_rad=EFFECTIVE,half_metrics_displacement_support_nm_rad=old["support_nm_rad"],
                zero_metrics_displacement_support_nm_rad=EFFECTIVE,cases=cases,
                scope="Two development configurations. Both support verdicts cover the frozen 0–10% loss range. "
                      "Rigid dwell and sampled one-way structural displacement are evaluated independently.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
