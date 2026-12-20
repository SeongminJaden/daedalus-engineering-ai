"""Compare matched half-bin and zero-phase development compliance at the midpoint wall."""
from concurrent.futures import ProcessPoolExecutor
import json

from . import embodiment_development_compliance as base

PARENT = "embodiment-development-compliance-v1.json"
PARENT_SHA = "e04bee13a5d2031c16c9adab5ec402190cead61171001a5c860c724a8a59c48c"
SOURCES = {
    "embodiment-wall-profile-first-midpoint-v1.json": "09390f21941661492ca87f9a371d71c316ec3ed8b576bd476d72585da5037e7a",
    "embodiment-wall-profile-second-midpoint-v1.json": "89daaebb533fbd271a5d42be162dc30990b25d6b85f1985ac28058b778ef4aa1",
}


def half_case(filename):
    return base.case(filename, source_sha=SOURCES[filename], phase=.5)


def interval(rows):
    if any(r["status"] != "feasible" for r in rows):
        return None
    lo = max(r["minimum_effective_nm_rad"] for r in rows)
    hi = min((r["maximum_effective_nm_rad"] for r in rows if r["maximum_effective_nm_rad"] is not None), default=None)
    return [lo,hi] if hi is None or hi >= lo else None


def combine(prior, half):
    pairs = []
    zero = prior["cases"]
    if prior["velocity_phase"] != 0 or len(zero) != 2 or len(half) != 2:
        raise ValueError("Expected two matched pairs")
    for a,b in zip(zero,half,strict=True):
        if any(a[k]!=b[k] for k in ("task_id","task_sha256","effective_baseline_nm_rad","budget_m","sample_count")):
            raise ValueError("Incompatible paired development cases")
        feasible = a["status"] == b["status"] == "feasible"
        pairs.append(dict(task_id=b["task_id"],zero_binding_tick=a["lower_binding_tick"],
                          half_binding_tick=b["lower_binding_tick"],
                          half_minus_zero_minimum_nm_rad=b["minimum_effective_nm_rad"]-a["minimum_effective_nm_rad"] if feasible else None,
                          half_minus_zero_peaks_m={k:b["peaks"][k]["displacement_m"]-v["displacement_m"] for k,v in a["peaks"].items()}))
    return dict(schema="daedalus.development_compliance.v2",parent_sha256=PARENT_SHA,split=prior["split"],
                wall_mm=prior["wall_mm"],assignment=prior["assignment"],source_sha256={**prior["source_sha256"],**SOURCES},
                zero_phase_cases=zero,half_phase_cases=half,station_comparisons=pairs,
                zero_interval_nm_rad=prior["common_effective_interval_nm_rad"],half_interval_nm_rad=interval(half),
                common_effective_interval_nm_rad=interval(zero+half),
                scope="Four frozen midpoint development runs. Stiffness bounds cover sampled equivalent-static "
                      "displacement at 192 Hz under the two specified velocity encoder phases.")


def study():
    prior = base.ref.frozen(PARENT,PARENT_SHA)
    with ProcessPoolExecutor(max_workers=2) as pool:
        return combine(prior,list(pool.map(half_case,SOURCES)))


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
