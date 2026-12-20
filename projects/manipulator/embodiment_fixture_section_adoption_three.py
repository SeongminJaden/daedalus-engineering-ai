"""Complete the four discrete early-mass adoption schedules on station 01."""
from concurrent.futures import ProcessPoolExecutor
import json

from .embodiment_fixture_section_adoption_two import READINGS, EFFECTIVE, NOMINAL, SOURCE, assess, difference, measure, ref, verify

TWO_SHA="edd91c78004e12e03dd656c80f7e65c852d1bba4d7e9dbeba77b54a97969b4b2"


def simulate(reading):
    return measure(5.9,controller_wall_mm=reading,velocity_phase=0.,support=EFFECTIVE,adoption_updates=3)


def study():
    old=ref.frozen("embodiment-fixture-section-adoption-two-v1.json",TWO_SHA)
    matrix=ref.frozen("embodiment-fixture-section-origin-matrix-v1.json",SOURCE)
    rows=[]
    with ProcessPoolExecutor(max_workers=2) as pool:
        for reading,case in zip(READINGS,pool.map(simulate,READINGS),strict=True):
            baseline,=(r["zero"] for r in matrix["cases"] if (r["actual_mm"],r["indicated_mm"])==(5.90,reading))
            c,=(r for r in old["cases"] if r["indicated_mm"]==reading)
            three=assess(case,baseline)
            n=case["outcome"]["prefix_count"]
            verified=all(verify(three,n,c[k]) for k in ("one_update","two_updates"))
            rows.append(dict(indicated_mm=reading,one_update=c["one_update"],two_updates=c["two_updates"],
                             three_updates=three,four_updates=c["four_updates"],four_update_rating=c["four_update_rating"],
                             one_two_three_prefix_verified=verified,four_update_prefix_verified=False,
                             three_minus_two=difference(c["two_updates"],three),
                             three_minus_four=difference(c["four_updates"],three)))
    return dict(schema="daedalus.fixture_section_adoption_three.v1",source_sha256=[TWO_SHA,SOURCE],
                split="development",task_id=old["task_id"],actual_mm=5.90,velocity_phase=0.,
                nominal_stiffness_nm_rad=NOMINAL,effective_stiffness_nm_rad=EFFECTIVE,cases=rows,
                scope="Two new three-update trajectories. One through three share verified pre-update hashes and fits "
                      "when all 98 samples are present; archived four-update prefixes unavailable. "
                      "Discrete durations, sampled one-way structural estimates.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
