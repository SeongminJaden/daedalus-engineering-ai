"""Compare two-update payload adoption with the frozen one- and four-update controls."""
from concurrent.futures import ProcessPoolExecutor
import json
from .embodiment_fixture_section_adoption import READINGS, EFFECTIVE, NOMINAL, SOURCE, assess, difference, measure, ref

ADOPTION_SHA="1c977eac98c6ce014f6eac042f211dc08748b0e56bad4b5cd4cddd390df0a443"


def simulate(reading):
    return measure(5.9,controller_wall_mm=reading,velocity_phase=0.,support=EFFECTIVE,adoption_updates=2)


def verify(two, count, one):
    complete_prefix=count==98
    if complete_prefix and (two["prefix_sha256"]!=one["prefix_sha256"] or two["fit"]!=one["fit"]):
        raise ValueError("One- and two-update prefixes or estimator fits differ")
    return complete_prefix


def study():
    old=ref.frozen("embodiment-fixture-section-adoption-v1.json",ADOPTION_SHA)
    matrix=ref.frozen("embodiment-fixture-section-origin-matrix-v1.json",SOURCE)
    rows=[]
    with ProcessPoolExecutor(max_workers=2) as pool:
        for reading,case in zip(READINGS,pool.map(simulate,READINGS),strict=True):
            prior,=(r["zero"] for r in matrix["cases"] if (r["actual_mm"],r["indicated_mm"])==(5.90,reading))
            control,=(r for r in old["cases"] if r["indicated_mm"]==reading)
            one,four=control["immediate"],control["four_updates"]
            two=assess(case,prior)
            checked=verify(two,case["outcome"]["prefix_count"],one)
            rows.append(dict(indicated_mm=reading,one_update=one,two_updates=two,four_updates=four,
                             four_update_rating=control["four_update_rating"],one_two_prefix_verified=checked,
                             four_update_prefix_verified=False,two_minus_one=difference(one,two),
                             two_minus_four=difference(four,two)))
    return dict(schema="daedalus.fixture_section_adoption_two.v1",source_sha256=[ADOPTION_SHA,SOURCE],
                split="development",task_id=old["task_id"],velocity_phase=0.,actual_mm=5.90,
                nominal_stiffness_nm_rad=NOMINAL,effective_stiffness_nm_rad=EFFECTIVE,cases=rows,
                scope="Only two-update runs newly simulated. One/two pre-update states, applied torques and fits "
                      "compared, four-update controls lack the state/torque hash. Sampled one-way structural screen.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
