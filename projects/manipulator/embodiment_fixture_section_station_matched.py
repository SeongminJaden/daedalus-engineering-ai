"""Signed placement penalties relative to exact wall readings on two development tasks."""
from concurrent.futures import ProcessPoolExecutor
import json
from .embodiment_fixture_section_station_cross import SOURCE, EFFECTIVE, NOMINAL, assess, difference, ref, transfer

CROSS_SHA="c9df1b6bab44b2cd8d1484e77651e33e31ff10d3e9403a099eadfc5abb753887"
NEW=((5.90,0.),(5.90,.5))


def study():
    src=ref.frozen("embodiment-fixture-section-origin-matrix-v1.json",SOURCE)
    prior=ref.frozen("embodiment-fixture-section-station-cross-v1.json",CROSS_SHA)
    if prior["split"]!="development" or prior["source_sha256"][0]!=SOURCE:
        raise ValueError("Unexpected comparison lineage")
    controls,=(r for r in src["cases"] if (r["actual_mm"],r["indicated_mm"])==(5.90,5.90))
    cases={(r["indicated_mm"],r["velocity_phase"]):r for r in prior["cases"]}
    if set(cases)!={(w,p) for w in (5.88,5.92) for p in (0.,.5)}:
        raise ValueError("Incomplete crossed controls")
    with ProcessPoolExecutor(max_workers=2) as pool:
        for cell,result in zip(NEW,pool.map(transfer,NEW),strict=True):
            w,p=cell
            key="half" if p else "zero"
            cases[cell]=dict(actual_mm=5.90,indicated_mm=w,velocity_phase=p,station01=controls[key]["metrics"],
                             station01_rating=controls["ratings"][key],station02=assess(result,controls[key]),
                             station01_peak_support_nm_rad=src[f"{key}_metrics_displacement_support_nm_rad"])
    penalties=[]
    for station in ("station01","station02"):
        for w in (5.88,5.92):
            for p in (0.,.5):
                a,b=cases[5.90,p],cases[w,p]
                penalties.append(dict(station=station,velocity_phase=p,indicated_mm=w,
                                      reading_minus_matched=difference(a[station],b[station])))
    valid=[r for r in penalties if r["reading_minus_matched"]["terminal_m"] is not None]
    worst=max((r["reading_minus_matched"]["terminal_m"] for r in valid),default=None)
    return dict(schema="daedalus.fixture_section_station_matched.v1",source_sha256=[SOURCE,CROSS_SHA],
                split="development",actual_wall_mm=5.90,nominal_stiffness_nm_rad=NOMINAL,
                effective_stiffness_nm_rad=EFFECTIVE,new_station02_cells=NEW,
                cases=[cases[k] for k in sorted(cases)],signed_penalties=penalties,
                complete_position_contrasts=len(valid),worst_observed_terminal_increase_m=worst,
                governing_contrasts=[r for r in valid if r["reading_minus_matched"]["terminal_m"]==worst],
                scope="Each contrast subtracts the exact-reading run at the same station and encoder origin. "
                      "Signed differences compare scalar errors. One-way modeled displacement uses a fixed "
                      "support within each contrast. Two development stations only.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
