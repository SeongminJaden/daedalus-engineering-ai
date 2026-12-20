"""Measure midpoint compliance under torque-only geometry correction at zero encoder phase."""
from concurrent.futures import ProcessPoolExecutor
import json

from . import embodiment_development_compliance_v2 as previous

PARENT = "embodiment-development-compliance-v2.json"
PARENT_SHA = "46a9b3d3c3c3d6de7828c902ecb9e5f12bae1392b61fe15da7f35802c2b78aca"


def replay(filename):
    return previous.base.case(filename, source_sha=previous.SOURCES[filename], phase=0., assignment="torque_only")


def combine(prior, fresh):
    zero = prior["zero_phase_cases"]
    if len(zero) != 2 or len(fresh) != 2:
        raise ValueError("Expected two torque-only vs matched station pairs")
    pairs = []
    for matched,corrected in zip(zero,fresh,strict=True):
        if any(matched[k]!=corrected[k] for k in ("task_id","task_sha256","sample_count","budget_m","effective_baseline_nm_rad")):
            raise ValueError("Incompatible development trials")
        feasible = matched["status"] == corrected["status"] == "feasible"
        pairs.append(dict(task_id=matched["task_id"], matched_binding_tick=matched["lower_binding_tick"],
                          torque_only_binding_tick=corrected["lower_binding_tick"],
                          torque_only_minus_matched_minimum_nm_rad=corrected["minimum_effective_nm_rad"]-matched["minimum_effective_nm_rad"] if feasible else None,
                          torque_only_minus_matched_peaks_m={k:v["displacement_m"]-matched["peaks"][k]["displacement_m"]
                                                           for k,v in corrected["peaks"].items()}))
    return dict(schema="daedalus.development_compliance.v3",parent_sha256=PARENT_SHA,matched=prior,
                split="development",source_sha256=previous.SOURCES,model_walls_mm=dict(physical=5.96,torque=5.96,predictor=5.94,estimator=5.94),
                velocity_phase=0.,torque_only_cases=fresh,station_comparisons=pairs,
                torque_only_interval_nm_rad=previous.interval(fresh),
                common_effective_interval_nm_rad=previous.interval(zero+prior["half_phase_cases"]+fresh),
                scope="Six sampled development trajectories. Torque-only comparison uses zero phase in both arms of each comparison. "
                      "The structural estimate is one-way and covers the 1 micrometre displacement limit.")


def study():
    prior = previous.base.ref.frozen(PARENT,PARENT_SHA)
    with ProcessPoolExecutor(max_workers=2) as pool:
        return combine(prior,list(pool.map(replay,previous.SOURCES)))


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
