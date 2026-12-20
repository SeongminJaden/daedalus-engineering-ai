"""Correct predictor and torque geometry while keeping the payload estimator underbiased."""
from concurrent.futures import ProcessPoolExecutor
import json

from . import embodiment_wall_profile_predictor as prior

FIVE_SHA = "b43b1a7e1afffdafad8f019490746b394963ef40c1df9a76db35bf48d55382bf"
bias = prior.bias


def replay(fractions):
    return bias.prior.pilot.simulate(len(fractions), wall_mm=5.94, indicated_mm=5.92,
                                     predictor_matches_physical=True, torque_matches_physical=True,
                                     adoption_fractions=fractions)


def difference(trial, cell, base, old_cell):
    full = trial["prefix_count"] == base["prefix_count"] == 98
    def delta(value, previous):
        return None if value is None or previous is None else value - previous
    return dict(prior_pass=old_cell["passed"],paired_pass=cell["passed"],
                prefix_matches=(trial["prefix_sha256"]==base["prefix_sha256"]) if full else None,
                fit_mass_change_kg=delta(cell["fit_mass_kg"],old_cell["fit_mass_kg"]),
                effective_margin_change_nm_rad=delta(cell["effective_margin_nm_rad"],old_cell["effective_margin_nm_rad"]),
                tracking_margin_change_m=delta(cell["tracking_margin_m"],old_cell["tracking_margin_m"]))


def study():
    ref=bias.prior.ref
    five=ref.frozen("embodiment-wall-profile-predictor-v1.json",FIVE_SHA)
    torque=ref.frozen("embodiment-wall-profile-torque-v1.json",five["source_sha256"]["torque_only"])
    matched=ref.frozen("embodiment-wall-profile-screen-v1.json",five["source_sha256"]["matched"])
    biased=ref.frozen("embodiment-wall-profile-bias-negative-v1.json",five["source_sha256"]["fully_biased"])
    control=ref.frozen("embodiment-wall-lower-endpoint-v1.json",five["source_sha256"]["limits"])
    vectors=[c["fractions"] for c in five["cases"]]
    with ProcessPoolExecutor(max_workers=2) as pool:
        trials=list(pool.map(replay,vectors))
    a,b=trials
    shared=a["prefix_count"]==b["prefix_count"]==98
    if shared and (a["prefix_sha256"]!=b["prefix_sha256"] or a["run"]["fit"]!=b["run"]["fit"]):
        raise ValueError("Pre-adoption histories or fits differ across schedules")
    cases=[]
    for i,trial in enumerate(trials):
        old=five["cases"][i]["comparison"]
        cell=prior.summarize({"fully_biased":biased["cases"][i]["trial"],"paired":trial},control)["paired"]
        contrasts={name:difference(trial,cell,archive["cases"][i]["trial"],old[name])
                   for name,archive in (("matched",matched),("torque_only",torque))}
        cases.append(dict(fractions=vectors[i],trial=trial,comparison={**old,"paired":cell},contrasts=contrasts))
    return dict(schema="daedalus.wall_profile_pair.v1",source_sha256={"five":FIVE_SHA,**five["source_sha256"]},
                split=five["split"],task_id=five["task_id"],task_sha256=five["task_sha256"],velocity_phase=0.,
                actual_wall_mm=5.94,model_walls_mm={**five["model_walls_mm"],"paired":dict(predictor=5.94,torque=5.94,estimator=5.92)},
                nominal_nm_rad=five["nominal_nm_rad"],required_margin_nm_rad=five["required_margin_nm_rad"],
                tracking_cap_m=five["tracking_cap_m"],displacement_limit_m=five["displacement_limit_m"],
                common_prefix_and_fit_verified=shared,cases=cases,
                scope="One discrete development station, matched predictor and torque dimensions with biased estimator. "
                      "Prescribed limits and frozen schedules; sampled one-way structural response.")


if __name__=="__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
