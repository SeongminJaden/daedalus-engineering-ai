"""Replay the first 5.92 mm supplemental trial under the frozen v7 schedule."""
import json

from . import embodiment_wall_profile_selector as single
from .embodiment_wall_profile_bias_matrix import cell
from . import embodiment_wall_profile_station_upper as station

WALL = 5.92
READING = 5.90
CONTROL = "embodiment-wall-lower-endpoint-v1.json"
PRIMARY = "embodiment-wall-profile-supplement-v1.json"
prior = station.transfer.bias.prior


PRIMARY_SHA = "09cffc86891fbd48cefd8c0e72e7b2e75b265bfa3588d26f767a854df0972141"


def checkpoint():
    return single.grid.ref.frozen(PRIMARY, PRIMARY_SHA)


def verified_record(evidence, supplement):
    """Verify the primary archive and reconstruct its scored trial for the existing selector."""
    if supplement != checkpoint():
        raise ValueError("Supplement differs from the digest-verified primary archive")
    expected_links = {single.FILE: single.SHA, CONTROL: evidence["sources"][CONTROL],
                      "embodiment-task-family-v1.json": station.transfer.MANIFEST_SHA256}
    expected = dict(schema="daedalus.wall_profile_supplement.v1", split="development",
                    task_id=prior.pilot.TASK, task_sha256=prior.pilot.TASK_SHA, physical_wall_mm=WALL,
                    torque_wall_mm=WALL, predictor_and_estimator_wall_mm=READING, assignment="torque_only",
                    velocity_phase=.5, fractions=evidence["fractions"], limits=evidence["limits"],
                    source_sha256=expected_links)
    if any(supplement.get(k) != value for k, value in expected.items()):
        raise ValueError("Incompatible supplemental protocol")
    control = single.grid.ref.frozen(CONTROL, expected_links[CONTROL])
    trial = supplement["trial"]
    if prior.verdict(trial, control) != supplement["verdict"]:
        raise ValueError("Supplemental trial verdict mismatch")
    scored = cell(-20, trial, control)
    return dict(station=prior.pilot.TASK, wall_mm=WALL, assignment="torque_only", velocity_phase=.5,
                source_file=PRIMARY, source_sha256=PRIMARY_SHA, status="pass" if scored["passed"] else "fail",
                failure_reasons=scored["failure_reasons"], metrics=single.grid.midpoint.metrics(trial))


def study():
    base = single.checkpoint()
    control = single.grid.ref.frozen(CONTROL, base["sources"][CONTROL])
    manifest = station.transfer.load_spec((single.grid.ref.ROOT / "embodiment-task-family-v1.json").read_bytes())
    task, = (t for t in manifest["tasks"] if t["task_id"] == prior.pilot.TASK)
    if task["split"] != "development" or task["task_sha256"] != prior.pilot.TASK_SHA:
        raise ValueError("Unexpected development task")
    fractions = base["fractions"]
    trial = prior.pilot.simulate(len(fractions), wall_mm=WALL, adoption_fractions=fractions,
                                 indicated_mm=READING, torque_matches_physical=True, velocity_phase=.5)
    return dict(schema="daedalus.wall_profile_supplement.v1", split=task["split"], task_id=task["task_id"],
                task_sha256=task["task_sha256"], physical_wall_mm=WALL, predictor_and_estimator_wall_mm=READING,
                torque_wall_mm=WALL, assignment="torque_only", velocity_phase=.5, fractions=fractions,
                limits=base["limits"], source_sha256={single.FILE:single.SHA, CONTROL:base["sources"][CONTROL],
                "embodiment-task-family-v1.json":station.transfer.MANIFEST_SHA256},
                trial=trial, verdict=prior.verdict(trial, control))


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, sort_keys=True, allow_nan=False))
