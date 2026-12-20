"""Test signed wall-reading errors on the thicker plant at the half-bin origin."""
from concurrent.futures import ProcessPoolExecutor
import json

from .embodiment_fixture_section_design_thick import RATINGS, SELECTOR_SHA, SOURCE, compare, measure, ref

THICK_SHA="0f1d309a68eafaec44dcfe92e1435108e853026378f12670e88ed7222b060031"
READINGS=(6.08,6.12)


def simulate(reading):
    return measure(6.10,controller_wall_mm=reading,velocity_phase=.5,support=RATINGS[3]*9/10,adoption_updates=3)


def study():
    matched=ref.frozen("embodiment-fixture-section-design-thick-v1.json",THICK_SHA)
    matrix=ref.frozen("embodiment-fixture-section-origin-matrix-v1.json",SOURCE)
    if matched["source_sha256"]!=[SELECTOR_SHA,SOURCE] or matched["nominal_stiffness_nm_rad"]!={str(k):v for k,v in RATINGS.items()}:
        raise ValueError("Archived matched geometry or ratings differ")
    exact,=(c for c in matched["cases"] if c["velocity_phase"]==.5)
    cases=[dict(indicated_mm=6.10,**exact)]
    with ProcessPoolExecutor(max_workers=2) as pool:
        for reading,result in zip(READINGS,pool.map(simulate,READINGS),strict=True):
            old,=(r["half"] for r in matrix["cases"] if (r["actual_mm"],r["indicated_mm"])==(6.10,reading))
            cases.append(dict(indicated_mm=reading,**compare(.5,result,old,matrix["half_metrics_displacement_support_nm_rad"])))
    cases.sort(key=lambda c:c["indicated_mm"])
    comparisons=[]
    for k in ("three_updates","four_updates"):
        def demand(c):
            return c[k]["required_stiffness_nm_rad"]
        valid=[c for c in cases if demand(c) is not None]
        peak=max((demand(c) for c in valid),default=None)
        comparisons.append(dict(schedule=k,assessed=len(valid),highest_required_stiffness_nm_rad=peak,
                                governing_readings_mm=[c["indicated_mm"] for c in valid if demand(c)==peak],
                                change_from_matched_nm_rad=[dict(indicated_mm=c["indicated_mm"],
                                    change=demand(c)-demand(exact) if demand(c) is not None and demand(exact) is not None else None)
                                    for c in cases]))
    return dict(schema="daedalus.fixture_section_design_thick_half.v1",split="development",source_sha256=[THICK_SHA,SOURCE],
                task_id=matched["task_id"],velocity_phase=.5,actual_mm=6.10,budget_m=matched["budget_m"],
                nominal_stiffness_nm_rad=matched["nominal_stiffness_nm_rad"],three_peak_support_nm_rad=RATINGS[3]*9/10,
                cases=cases,reading_comparisons=comparisons,scope="Two new three-update runs plus frozen matched and "
                      "four-update controls. Separate frozen ratings after 10% loss, with four-update displacement "
                      "peaks reported at their archived support. Sampled synthetic development conditions.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
