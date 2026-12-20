"""Isolate estimator wall calibration with the torque and predictor models held at 5.92 mm."""
from concurrent.futures import ProcessPoolExecutor
import json

from . import embodiment_wall_profile_bias_matrix as matrix

bias = matrix.bias


def replay(vector):
    return bias.prior.pilot.simulate(len(vector), wall_mm=5.94, indicated_mm=5.92,
                                     estimator_matches_physical=True, adoption_fractions=vector)


def compare(old, trial, control):
    base = old["trial"]
    prefix = base["prefix_count"] == trial["prefix_count"] == 98
    if prefix and trial["prefix_sha256"] != base["prefix_sha256"]:
        raise ValueError("Plant or controller changed before the estimator update")
    if trial["forearm_mass_kg"] is not None and trial["forearm_mass_kg"] != base["forearm_mass_kg"]:
        raise ValueError("Changed physical mass")
    old_cell = matrix.cell(-20,base,control)
    new_cell = matrix.cell(-20,trial,control)
    return dict(fractions=old["fractions"], trial=trial, common_pre_adoption_verified=prefix,
                fully_biased=old_cell, estimator_calibrated=new_cell,
                fully_biased_fit_kg=base["run"]["fit"]["mass_kg"] if base["run"]["fit"] else None)


def study():
    old = bias.prior.ref.frozen("embodiment-wall-profile-bias-negative-v1.json", matrix.NEGATIVE_SHA)
    control = bias.prior.ref.frozen("embodiment-wall-lower-endpoint-v1.json", bias.prior.CONTROL_SHA)
    vectors = [c["fractions"] for c in old["cases"]]
    with ProcessPoolExecutor(max_workers=2) as pool:
        trials = list(pool.map(replay,vectors))
    if all(t["prefix_count"] == 98 for t in trials) and trials[0]["run"]["fit"] != trials[1]["run"]["fit"]:
        raise ValueError("Identical histories produced different fits")
    return dict(schema="daedalus.wall_profile_estimator.v1",split="development",task_id=old["task_id"],
                task_sha256=old["task_sha256"],velocity_phase=0.,actual_wall_mm=5.94,
                predictor_wall_mm=5.92,torque_wall_mm=5.92,estimator_wall_mm=5.94,
                source_sha256=[matrix.NEGATIVE_SHA,bias.prior.CONTROL_SHA],nominal_nm_rad=old["nominal_nm_rad"],
                required_margin_nm_rad=old["required_margin_nm_rad"],tracking_cap_m=old["tracking_cap_m"],
                displacement_limit_m=old["displacement_limit_m"],mass_cap_kg=old["mass_cap_kg"],
                loss_fraction=old["loss_fraction"],cases=[compare(o,t,control) for o,t in zip(old["cases"],trials,strict=True)],
                scope="Diagnostic exact estimator geometry, same causal payload-fit observations, early estimate retained through hold. "
                      "One discrete station, wall reading and encoder origin. Sampled one-way structural response.")


if __name__ == "__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
