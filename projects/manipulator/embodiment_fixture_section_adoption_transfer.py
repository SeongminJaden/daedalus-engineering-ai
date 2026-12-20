"""Transfer a station 01 three-update support design to two station 02 readings."""
from concurrent.futures import ProcessPoolExecutor
from functools import partial
import json
import math

from .embodiment_fixture_section_adoption import MATCHED_SHA, measure, ref
from .embodiment_fixture_section_support_tolerance import check

MATRIX_SHA="e40a2d5caac4192b0ee6c9aace1889a4c3034709967d55da0456c37d46624b61"
NOMINAL=2_025_877
EFFECTIVE=NOMINAL*9/10
READINGS=(5.88,5.90)


def simulate(reading, *, phase=.5):
    return measure(5.90,controller_wall_mm=reading,velocity_phase=phase,support=EFFECTIVE,
                   adoption_updates=3,task_id="panel_rows-02")


def study(*, phase=.5):
    matrix=ref.frozen("embodiment-fixture-section-adoption-matrix-v1.json",MATRIX_SHA)
    prior=ref.frozen("embodiment-fixture-section-station-matched-v1.json",MATCHED_SHA)
    if math.ceil(matrix["common_sizing"]["three"]["minimum_nominal_nm_rad"])!=NOMINAL:
        raise ValueError("Unexpected frozen rating")
    rows=[]
    with ProcessPoolExecutor(max_workers=2) as pool:
        for reading,case in zip(READINGS,pool.map(partial(simulate,phase=phase),READINGS),strict=True):
            four,=(r["station02"] for r in prior["cases"] if (r["indicated_mm"],r["velocity_phase"])==(reading,phase))
            out=case["outcome"]
            run=out["run"]
            struct=out["structure"]
            if out["task_sha256"]!=four["task_sha256"] or list(case["plant_section_mm"])!=[80,100,5.90]:
                raise ValueError("Incorrect task or actual plant")
            verified=out["prefix_count"]==98
            if verified and (out["prefix_sha256"]!=four["prefix_sha256"] or run["fit"]!=four["fit"]):
                raise ValueError("Pre-update state or torque history differs")
            rating=None
            complete=run["status"]=="completed" and out["sample_count"]==768
            if complete and struct["finite_solution"]:
                rating=check({"three":(struct["minimum_nm_rad"],struct["maximum_nm_rad"])},NOMINAL,.10)["three"]
            rows.append(dict(indicated_mm=reading,three_updates=dict(run=run,peaks=case["peaks"],
                             prefix_sha256=out["prefix_sha256"],sample_count=out["sample_count"],rating=rating,
                             required_stiffness_nm_rad=struct["minimum_nm_rad"] if complete else None),
                             four_updates=four,same_prefix_and_fit_verified=verified))
    return dict(schema="daedalus.fixture_section_adoption_transfer.v1",split="development",task_id="panel_rows-02",
                source_sha256=[MATRIX_SHA,MATCHED_SHA],actual_mm=5.90,velocity_phase=phase,budget_m=1e-6,
                three_nominal_stiffness_nm_rad=NOMINAL,three_effective_stiffness_nm_rad=EFFECTIVE,
                archived_four_nominal_stiffness_nm_rad=prior["nominal_stiffness_nm_rad"],
                archived_four_effective_stiffness_nm_rad=prior["effective_stiffness_nm_rad"],cases=rows,
                scope="Station 01 sizing frozen before two station 02 replays. Each schedule evaluated "
                      "at its own documented rating after 10% loss. One-way sampled structural estimates.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
