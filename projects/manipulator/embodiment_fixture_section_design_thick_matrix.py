"""Six frozen support comparisons on the station 01 6.10 mm plant."""
from concurrent.futures import ProcessPoolExecutor
import json

from .embodiment_fixture_section_design_thick_half import RATINGS, READINGS, SOURCE, THICK_SHA, compare, measure, ref
from .embodiment_fixture_section_design_selector import rigid

HALF_SHA="1abc078319886975c1ce86c3f5054df9309b3e3f0e3e674b6d2bd76977ab7d69"


def simulate(reading):
    return measure(6.10,controller_wall_mm=reading,velocity_phase=0.,support=RATINGS[3]*9/10,adoption_updates=3)


def summarize(rows,updates):
    three=updates==3
    metrics=[]
    for c in rows:
        run=c["three_updates"]["run"] if three else c["four_updates"]
        rating=c["three_updates"]["rating"] if three else c["four_update_rating"]
        metrics.append(dict(indicated_mm=c["indicated_mm"],velocity_phase=c["velocity_phase"],
                            support_pass=rating["passes"] if rating else None,
                            stiffness_margin_nm_rad=rating["lower_margin_nm_rad"] if rating else None,**rigid(run)))
    scored=[r for r in metrics if r["completed"] and r["transfer_rms_m"] is not None]
    worst=max((r["transfer_rms_m"] for r in scored),default=None)
    margin=min((r["stiffness_margin_nm_rad"] for r in metrics if r["stiffness_margin_nm_rad"] is not None),default=None)
    return dict(assigned=len(rows),completed=len(scored),dwell_passes=sum(r["dwell_pass"] for r in metrics),
                support_passes=sum(r["support_pass"] is True for r in metrics),clip_count=sum(r["clip_count"] for r in metrics),
                worst_transfer_rms_m=worst,worst_rms_cases=[r for r in scored if r["transfer_rms_m"]==worst],
                minimum_stiffness_margin_nm_rad=margin,limiting_cases=[r for r in metrics if margin is not None and r["stiffness_margin_nm_rad"]==margin])


def study():
    matched=ref.frozen("embodiment-fixture-section-design-thick-v1.json",THICK_SHA)
    half=ref.frozen("embodiment-fixture-section-design-thick-half-v1.json",HALF_SHA)
    archive=ref.frozen("embodiment-fixture-section-origin-matrix-v1.json",SOURCE)
    if half["source_sha256"]!=[THICK_SHA,SOURCE] or matched["nominal_stiffness_nm_rad"]!=half["nominal_stiffness_nm_rad"]:
        raise ValueError("Frozen design lineage differs")
    exact,=(r for r in matched["cases"] if r["velocity_phase"]==0.)
    rows=[*half["cases"],dict(indicated_mm=6.10,**exact)]
    with ProcessPoolExecutor(max_workers=2) as pool:
        for reading,raw in zip(READINGS,pool.map(simulate,READINGS),strict=True):
            control,=(r["zero"] for r in archive["cases"] if (r["actual_mm"],r["indicated_mm"])==(6.10,reading))
            rows.append(dict(indicated_mm=reading,**compare(0.,raw,control,archive["zero_metrics_displacement_support_nm_rad"])))
    rows.sort(key=lambda r:(r["indicated_mm"],r["velocity_phase"]))
    if [(r["indicated_mm"],r["velocity_phase"]) for r in rows]!=[(w,p) for w in (6.08,6.10,6.12) for p in (0.,.5)]:
        raise ValueError("Incomplete condition matrix")
    return dict(schema="daedalus.fixture_section_design_thick_matrix.v1",split="development",task_id=matched["task_id"],
                source_sha256=[THICK_SHA,HALF_SHA,SOURCE],actual_mm=6.10,nominal_stiffness_nm_rad=matched["nominal_stiffness_nm_rad"],
                three_peak_support_nm_rad=RATINGS[3]*9/10,budget_m=matched["budget_m"],
                cases=rows,summary={str(n):summarize(rows,n) for n in (3,4)},
                scope="Six discrete station 01 thick-wall comparisons using the two thin-wall support ratings "
                      "with up to 10% loss. Four-update displacements use the labeled archived support. "
                      "Sampled one-way structure, separate rigid dwell, no held-out tasks.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
