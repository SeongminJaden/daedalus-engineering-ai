"""Isolate torque-model wall calibration with an underreading predictor and estimator."""
from concurrent.futures import ProcessPoolExecutor
import json

from .embodiment_wall_profile_estimator import bias, matrix


def replay(vector):
    return bias.prior.pilot.simulate(len(vector), wall_mm=5.94, indicated_mm=5.92,
                                     torque_matches_physical=True, adoption_fractions=vector)


def compare(old, trial, control):
    base = old["trial"]
    if trial["forearm_mass_kg"] is not None and trial["forearm_mass_kg"] != base["forearm_mass_kg"]:
        raise ValueError("Changed physical mass")
    comparable = base["prefix_count"] == trial["prefix_count"] == 98
    return dict(fractions=old["fractions"], trial=trial, fully_biased=matrix.cell(-20,base,control),
                torque_calibrated=matrix.cell(-20,trial,control), fully_biased_prefix_sha256=base["prefix_sha256"],
                prefix_matches_fully_biased=(trial["prefix_sha256"] == base["prefix_sha256"]) if comparable else None,
                fully_biased_fit_kg=base["run"]["fit"]["mass_kg"] if base["run"]["fit"] else None)


def study():
    old = bias.prior.ref.frozen("embodiment-wall-profile-bias-negative-v1.json",matrix.NEGATIVE_SHA)
    control = bias.prior.ref.frozen("embodiment-wall-lower-endpoint-v1.json",bias.prior.CONTROL_SHA)
    with ProcessPoolExecutor(max_workers=2) as pool:
        trials = list(pool.map(replay,[row["fractions"] for row in old["cases"]]))
    a,b = trials
    shared = a["prefix_count"] == b["prefix_count"] == 98
    if shared and (a["prefix_sha256"] != b["prefix_sha256"] or a["run"]["fit"] != b["run"]["fit"]):
        raise ValueError("Pre-adoption histories or fits differ across calibrated schedules")
    return dict(schema="daedalus.wall_profile_torque.v1",split="development",task_id=old["task_id"],
                task_sha256=old["task_sha256"],velocity_phase=0.,actual_wall_mm=5.94,
                predictor_wall_mm=5.92,torque_wall_mm=5.94,estimator_wall_mm=5.92,
                source_sha256=[matrix.NEGATIVE_SHA,bias.prior.CONTROL_SHA], nominal_nm_rad=old["nominal_nm_rad"],
                required_margin_nm_rad=old["required_margin_nm_rad"],tracking_cap_m=old["tracking_cap_m"],
                displacement_limit_m=old["displacement_limit_m"],mass_cap_kg=old["mass_cap_kg"],
                loss_fraction=old["loss_fraction"],common_calibrated_prefix_and_fit_verified=shared,
                cases=[compare(o,t,control) for o,t in zip(old["cases"],trials,strict=True)],
                scope="Diagnostic torque-model correction, effective from first update. Closed-loop changes may alter "
                      "estimator observations. One development station and encoder origin, one-way sampled structural estimates.")


if __name__ == "__main__":
    print(json.dumps(study(),indent=2,sort_keys=True,allow_nan=False))
