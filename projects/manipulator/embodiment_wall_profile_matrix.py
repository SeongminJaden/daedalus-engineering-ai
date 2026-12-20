"""Frozen-profile comparison over two development stations and both matched wall endpoints."""
from concurrent.futures import ProcessPoolExecutor
import json

from . import embodiment_wall_profile_station as station

prior = station.prior
STATION_SHA = "884c2fa0b5943270818dd19deae940563f4a6676f795af65d8740ed906074414"
CELLS = [(task, wall) for task in (prior.pilot.TASK, station.TASK) for wall in (5.94, 5.98)]


def replay(fractions):
    return prior.pilot.simulate(len(fractions), wall_mm=5.98, adoption_fractions=fractions,
                                task_id=station.TASK, task_sha256=station.TASK_SHA)


def summarize(cells, control):
    if [(t, w) for t, w, _ in cells] != CELLS:
        raise ValueError("Expected one result for each frozen station and wall combination")
    records = []
    for task, wall, trial in cells:
        verdict = prior.verdict(trial, control)
        complete = trial["rigid"]["completed"] and trial["sample_count"] == 768
        peak = trial["common_support_peaks"].get("displacement_m")
        support = trial["support"]
        records.append(dict(task_id=task, wall_mm=wall, rigid=trial["rigid"], verdict=verdict,
                            tracking_margin_m=verdict["tracking_margin_m"],
                            displacement_margin_m=control["displacement_limit_m"]-peak["displacement_m"]
                            if complete and peak else None,
                            stiffness_surplus_nm_rad=support["effective_margin_nm_rad"]-prior.pilot.FLOOR
                            if complete and support else None))
    worst = {}
    for key in ("tracking_margin_m", "displacement_margin_m", "stiffness_surplus_nm_rad"):
        if any(r[key] is None for r in records):
            worst[key] = None
        else:
            r = min(records, key=lambda row: row[key])
            worst[key] = dict(value=r[key], task_id=r["task_id"], wall_mm=r["wall_mm"])
    return dict(cells=records, all_four_pass=all(r["verdict"]["all_pass"] for r in records),
                worst_margins=worst, manufacturing_mass_margin_kg=control["forearm_mass_cap_kg"]-control["worst_manufactured_mass_kg"])


def study():
    archives = [prior.ref.frozen(f"embodiment-wall-profile-{name}-v1.json", digest) for name, digest in
                (("screen", station.upper.LOWER_SHA), ("upper", station.UPPER_SHA), ("station", STATION_SHA))]
    control = prior.ref.frozen("embodiment-wall-lower-endpoint-v1.json", prior.CONTROL_SHA)
    vectors = [r["profile"]["fractions"] for r in archives[0]["cases"]]
    if any([r["fractions"] for r in archive["cases"]] != vectors for archive in archives[1:]):
        raise ValueError("Frozen schedules differ")
    with ProcessPoolExecutor(max_workers=2) as pool:
        trials = list(pool.map(replay, vectors))
    a, b = trials
    common = a["prefix_count"] == b["prefix_count"] == 98
    if common and (a["prefix_sha256"] != b["prefix_sha256"] or a["run"]["fit"] != b["run"]["fit"]):
        raise ValueError("Different pre-update histories or fits")
    cases = []
    for i, (fractions, trial) in enumerate(zip(vectors, trials, strict=True)):
        paired = [archive["cases"][i]["trial"] for archive in archives] + [trial]
        cells = [(task, wall, run) for (task, wall), run in zip(CELLS, paired, strict=True)]
        cases.append(dict(fractions=fractions, new_trial=trial, **summarize(cells, control)))
    return dict(schema="daedalus.wall_profile_matrix.v1", split="development", velocity_phase=0.,
                source_sha256=[station.upper.LOWER_SHA, station.UPPER_SHA, STATION_SHA, prior.CONTROL_SHA],
                task_sha256={prior.pilot.TASK:prior.pilot.TASK_SHA, station.TASK:station.TASK_SHA},
                upper_station02_common_prefix_and_fit_verified=common, cases=cases,
                support_nominal_nm_rad=prior.pilot.NOMINAL, loss_fraction=.1, required_stiffness_margin_nm_rad=prior.pilot.FLOOR,
                tracking_cap_m=prior.TRACKING_CAP, displacement_cap_m=control["displacement_limit_m"],
                mass_cap_kg=control["forearm_mass_cap_kg"],
                scope="Matched readings at two discrete endpoints on two development stations. "
                      "Structural displacement is a one-way estimate on sampled rigid states.")


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, sort_keys=True, allow_nan=False))
