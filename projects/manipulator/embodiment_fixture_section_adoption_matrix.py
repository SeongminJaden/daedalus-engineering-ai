"""Common three- and four-update support sizing across six thin-wall conditions."""
from concurrent.futures import ProcessPoolExecutor
import json

from .embodiment_fixture_section_adoption_low import DESIGN_SHA, EFFECTIVE, NOMINAL, SOURCE, measure, ref
from .embodiment_fixture_section_support_tolerance import check, screen

LOW_SHA="cba662a699f9d0e750f4bcfad09438dd2e3e18907e32c79a3f977093573826e6"
NEW=(5.90,5.92)


def simulate(reading):
    return measure(5.90,controller_wall_mm=reading,velocity_phase=.5,support=EFFECTIVE,adoption_updates=3)


def study():
    design=ref.frozen("embodiment-fixture-section-adoption-design-v1.json",DESIGN_SHA)
    matrix=ref.frozen("embodiment-fixture-section-origin-matrix-v1.json",SOURCE)
    low=ref.frozen("embodiment-fixture-section-adoption-low-v1.json",LOW_SHA)
    if low["nominal_stiffness_nm_rad"]!=NOMINAL or low["source_sha256"]!=[DESIGN_SHA,SOURCE]:
        raise ValueError("Unexpected frozen transfer protocol")
    four={ (r["indicated_mm"],phase):r[key] for r in matrix["cases"] if r["actual_mm"]==5.90
           for phase,key in ((0.,"zero"),(.5,"half")) }
    three={}
    for r in low["cases"]:
        case=r["three_updates"]
        three[5.88,r["velocity_phase"]]=case["stiffness_interval_nm_rad"]
    prior,=(r for r in design["schedules"] if r["updates"]==3)
    for r in prior["cases"]:
        three[r["indicated_mm"],0.]=r["stiffness_interval_nm_rad"]
    new=[]
    with ProcessPoolExecutor(max_workers=2) as pool:
        for reading,result in zip(NEW,pool.map(simulate,NEW),strict=True):
            case=result["outcome"]
            struct=case["structure"]
            run=case["run"]
            control=four[reading,.5]
            if struct and (struct["width_height_wall_mm"]!=control["dimensions_mm"] or struct["mass_kg"]!=control["mass_kg"]
                           or struct["principal_inertias_at_com_kg_m2"]!=control["inertia_kg_m2"]):
                raise ValueError("Actual plant differs from control")
            if run["fit"] and run["fit"]["mass_kg"]!=control["metrics"]["estimated_mass_kg"]:
                raise ValueError("Payload estimate differs from four-update control")
            valid=run["status"]=="completed" and case["sample_count"]==768 and struct and struct["finite_solution"]
            three[reading,.5]=[struct["minimum_nm_rad"],struct["maximum_nm_rad"]] if valid else None
            new.append(dict(indicated_mm=reading,velocity_phase=.5,run=run,peaks=result["peaks"],
                            prefix_sha256=case["prefix_sha256"],sample_count=case["sample_count"]))
    if set(three)!=set(four) or len(three)!=6:
        raise ValueError("Incomplete condition matrix")
    rows=[]
    bounds={"three":{},"four":{}}
    for (reading,phase),interval in sorted(three.items()):
        intervals={"three":interval,"four":four[reading,phase]["stiffness_interval_nm_rad"]}
        assessed={k:v for k,v in intervals.items() if v is not None}
        for k,v in assessed.items():
            bounds[k][f"{reading:.2f}/{phase}"]=v
        rows.append(dict(indicated_mm=reading,velocity_phase=phase,intervals=intervals,
                         frozen_rating_checks=check(assessed,NOMINAL,.10)))
    return dict(schema="daedalus.fixture_section_adoption_matrix.v1",source_sha256=[DESIGN_SHA,SOURCE,LOW_SHA],
                split="development",task_id=matrix["task_id"],actual_mm=5.90,nominal_transfer_rating_nm_rad=NOMINAL,
                new_peak_support_nm_rad=EFFECTIVE,new_half_bin_runs=new,cases=rows,
                common_sizing={k:screen(v,NOMINAL,.10) if len(v)==6 else None for k,v in bounds.items()},
                scope="Frozen transfer checks retain failures. Common ratings are sized retrospectively on "
                      "six sampled conditions per schedule. These ratings do not constitute independent validation.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
