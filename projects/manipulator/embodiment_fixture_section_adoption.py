"""Immediate vs four-update payload adoption at two fixed controller wall readings."""
from concurrent.futures import ProcessPoolExecutor
import json
from .embodiment_fixture_section_station_cross import difference
from .embodiment_fixture_section_station_transfer import EFFECTIVE, NOMINAL, SOURCE, assess, ref
from .embodiment_fixture_section_ramp_wall import measure

MATCHED_SHA="a2574d1eb482017448acd910578eb23f18bbf3c2e1334e5c050dbed992e12e1a"
READINGS=(5.90,5.92)


def immediate(reading):
    return measure(5.9,controller_wall_mm=reading,velocity_phase=0.,support=EFFECTIVE,adoption_updates=1)


def study():
    matched=ref.frozen("embodiment-fixture-section-station-matched-v1.json",MATCHED_SHA)
    matrix=ref.frozen("embodiment-fixture-section-origin-matrix-v1.json",SOURCE)
    rows=[]
    with ProcessPoolExecutor(max_workers=2) as pool:
        for reading,case in zip(READINGS,pool.map(immediate,READINGS),strict=True):
            prior,=(r["zero"] for r in matrix["cases"] if (r["actual_mm"],r["indicated_mm"])==(5.90,reading))
            archived,=(r for r in matched["cases"] if (r["indicated_mm"],r["velocity_phase"])==(reading,0.))
            old=archived["station01"]
            if old!=prior["metrics"] or archived["station01_peak_support_nm_rad"]!=EFFECTIVE:
                raise ValueError("Four-update control or support differs from frozen source")
            one=assess(case,prior)
            fit=one["fit"]
            same=bool(fit and fit["mass_kg"]==old["estimated_mass_kg"])
            if fit and not same:
                raise ValueError("Different initial payload estimate")
            rows.append(dict(indicated_mm=reading,immediate=one,four_updates=old,
                             four_update_rating=archived["station01_rating"],
                             estimate_equality_verified=same, preupdate_prefix_equality_verified=False,
                             immediate_minus_four=difference(old,one)))
    return dict(schema="daedalus.fixture_section_adoption.v1",source_sha256=[MATCHED_SHA,SOURCE],
                split="development",task_id="panel_rows-01",actual_mm=5.90,velocity_phase=0.,
                nominal_stiffness_nm_rad=NOMINAL,effective_stiffness_nm_rad=EFFECTIVE,cases=rows,
                scope="Only the estimate adoption duration changes within each reading. The archived four-update "
                      "summaries retain estimated mass but omit the pre-update state and torque hash. "
                      "Sampled one-way structural response. No reserved tasks evaluated.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
