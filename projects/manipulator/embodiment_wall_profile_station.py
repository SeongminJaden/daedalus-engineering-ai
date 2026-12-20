"""Transfer two frozen cumulative mass adoption schedules to development station 02."""
from concurrent.futures import ProcessPoolExecutor
import json

from . import embodiment_wall_profile_upper as upper
from .embodiment_fixture_section_wall_transfer import TASK, TASK_SHA

prior = upper.prior
UPPER_SHA = "8329b6ba039468e97eb1f59cb9d3b3ebfc9b42cdcf2a9bbe00df3c0e1c2ab9ed"


def replay(fractions):
    return prior.pilot.simulate(len(fractions), wall_mm=5.94, adoption_fractions=fractions,
                                task_id=TASK, task_sha256=TASK_SHA)


def compare(old, trial, control):
    result = upper.compare(old, trial, control)
    return dict(fractions=result["fractions"], trial=trial, verdict=result["verdict"],
                station01_verdict=result["lower_verdict"], both_stations_pass=result["both_sampled_endpoints_pass"],
                station02_minus_station01=result["upper_minus_lower"])


def study():
    first = prior.ref.frozen("embodiment-wall-profile-screen-v1.json", upper.LOWER_SHA)
    passed = prior.ref.frozen("embodiment-wall-profile-upper-v1.json", UPPER_SHA)
    control = prior.ref.frozen("embodiment-wall-lower-endpoint-v1.json", prior.CONTROL_SHA)
    vectors = [row["profile"]["fractions"] for row in first["cases"]]
    if vectors != [row["fractions"] for row in passed["cases"]] or not all(
            row["both_sampled_endpoints_pass"] for row in passed["cases"]):
        raise ValueError("Unexpected frozen endpoint controls")
    with ProcessPoolExecutor(max_workers=2) as pool:
        trials = list(pool.map(replay, vectors))
    a, b = trials
    common = a["prefix_count"] == b["prefix_count"] == 98
    if common and (a["prefix_sha256"] != b["prefix_sha256"] or a["run"]["fit"] != b["run"]["fit"]):
        raise ValueError("Different station 02 pre-update histories")
    return dict(schema="daedalus.wall_profile_station.v1", split="development", task_id=TASK, task_sha256=TASK_SHA,
                actual_wall_mm=5.94, indicated_wall_mm=5.94, velocity_phase=0., common_prefix_and_fit_verified=common,
                source_sha256=[upper.LOWER_SHA, UPPER_SHA, prior.CONTROL_SHA],
                nominal_nm_rad=prior.pilot.NOMINAL, loss_fraction=first["loss_fraction"],
                required_margin_nm_rad=prior.pilot.FLOOR, tracking_cap_m=prior.TRACKING_CAP,
                displacement_limit_m=first["displacement_limit_m"], mass_cap_kg=first["mass_cap_kg"],
                worst_manufactured_mass_kg=control["worst_manufactured_mass_kg"],
                cases=[compare(old, trial, control) for old, trial in zip(first["cases"], trials, strict=True)],
                scope="Matched reading, zero velocity origin and lower wall endpoint only on station 02. "
                      "Displacements are one-way estimates on sampled rigid-body states.")


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, sort_keys=True, allow_nan=False))
