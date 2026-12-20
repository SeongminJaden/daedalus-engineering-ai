"""Evaluate a frozen controller wall reading error on the station 01 lower endpoint."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from functools import partial
import json

from . import embodiment_wall_profile_upper as upper

prior = upper.prior
MATRIX_SHA = "144fdb1308b331401143ca612465738d33d55ffb631bf27bb187c2a1c324ce0d"


def replay(fractions, *, indicated_mm):
    return prior.pilot.simulate(len(fractions), wall_mm=5.94, adoption_fractions=fractions,
                                indicated_mm=indicated_mm)


def compare(matched, trial, control):
    if trial["forearm_mass_kg"] is not None and trial["forearm_mass_kg"] != matched["trial"]["forearm_mass_kg"]:
        raise ValueError("Wall reading changed the physical forearm mass")
    result = upper.compare(matched, trial, control)
    return dict(fractions=result["fractions"], trial=trial, verdict=result["verdict"],
                matched_verdict=result["lower_verdict"], biased_minus_matched=result["upper_minus_lower"])


def study(reading_error_um=-20):
    if reading_error_um not in (-20, 20):
        raise ValueError("Expected a signed 20 micrometre reading error")
    indicated = (5940 + reading_error_um) / 1000
    matched = prior.ref.frozen("embodiment-wall-profile-screen-v1.json", upper.LOWER_SHA)
    matrix = prior.ref.frozen("embodiment-wall-profile-matrix-v1.json", MATRIX_SHA)
    control = prior.ref.frozen("embodiment-wall-lower-endpoint-v1.json", prior.CONTROL_SHA)
    vectors = [r["profile"]["fractions"] for r in matched["cases"]]
    if vectors != [r["fractions"] for r in matrix["cases"]] or upper.LOWER_SHA not in matrix["source_sha256"]:
        raise ValueError("Changed frozen schedules")
    with ProcessPoolExecutor(max_workers=2) as pool:
        trials = list(pool.map(partial(replay, indicated_mm=indicated), vectors))
    a, b = trials
    shared = a["prefix_count"] == b["prefix_count"] == 98
    if shared and (a["prefix_sha256"] != b["prefix_sha256"] or a["run"]["fit"] != b["run"]["fit"]):
        raise ValueError("Different pre-adoption histories or estimates across profiles")
    return dict(schema="daedalus.wall_profile_bias.v1",split="development",task_id=prior.pilot.TASK,
                task_sha256=prior.pilot.TASK_SHA, velocity_phase=0., actual_wall_mm=5.94,
                indicated_wall_mm=indicated, reading_error_um=reading_error_um,
                source_sha256=[MATRIX_SHA,upper.LOWER_SHA,prior.CONTROL_SHA], common_prefix_and_fit_verified=shared,
                nominal_nm_rad=prior.pilot.NOMINAL, required_margin_nm_rad=prior.pilot.FLOOR, loss_fraction=.1,
                tracking_cap_m=prior.TRACKING_CAP, displacement_limit_m=control["displacement_limit_m"],
                mass_cap_kg=control["forearm_mass_cap_kg"], worst_manufactured_mass_kg=control["worst_manufactured_mass_kg"],
                cases=[compare(old, trial, control) for old, trial in zip(matched["cases"], trials, strict=True)],
                scope="Single discrete reading error shared by controller, predictor and mass estimator. "
                      "One development station and encoder phase. Beam loads follow the actual wall and sampled rigid trajectory.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reading-error-um", type=int, choices=(-20, 20), default=-20)
    print(json.dumps(study(parser.parse_args().reading_error_um), indent=2, sort_keys=True, allow_nan=False))
