"""Replicate the two frozen estimator phases on the second panel development station."""
from concurrent.futures import ProcessPoolExecutor
import hashlib
import json

from .embodiment_fixture_phase import ROOT, ZERO_SHA256, match, source
from .embodiment_fixture_replay import case

TASK = "panel_rows-02"
HALF_SHA256 = "a2cd64364bdab58764701b2dcec83780777f69ef4de7c2ffffbb4f3eea849ec0"


def controls():
    raw = (ROOT/"embodiment-fixture-phase-v1.json").read_bytes()
    if hashlib.sha256(raw).hexdigest() != HALF_SHA256:
        raise ValueError("First-station half-step archive digest mismatch")
    return source(), json.loads(raw)


def compare_stations(first, second):
    if (first["role"] != second["role"] or first["design_sha256"] != second["design_sha256"]
            or first["task_sha256"] == second["task_sha256"]):
        raise ValueError("Expected matching designs on distinct stations")
    def summary(row):
        at_end = row["at_4s"]
        return dict(passed=row["passed_sampled_task"],fitted_mass_kg=row["fit"]["mass_kg"],
                    transfer_position_rms_m=row["transfer_position_rms_m"],
                    transfer_orientation_rms_rad=row["transfer_orientation_rms_rad"],
                    confirmed_s=row["criterion"]["first_confirmed_s"],
                    terminal_position_m=at_end["position_norm_m"] if at_end else None)
    return dict(first_station=summary(first),second_station=summary(second))


def run(key):
    role,phase = key
    return case(role,phase,TASK)


def study():
    prior = controls()
    keys = [(role,phase) for role in ("candidate","baseline") for phase in (0.,.5)]
    with ProcessPoolExecutor(max_workers=4) as pool:
        rows = dict(zip(keys,pool.map(run,keys),strict=True))
    comparisons, pairs = [], []
    for role in ("candidate","baseline"):
        zero, half = rows[role,0.], rows[role,.5]
        checked = match(zero,half)
        pairs.append(dict(role=role,estimator_window_history_matches=checked["estimator_window_history_matches"],
                          transfer_scores_match=checked["transfer_scores_match"]))
        for phase,archive in zip((0.,.5),prior):
            control = next(row for row in archive["cases"] if row["role"] == role)
            comparisons.append(dict(role=role,velocity_phase=phase,**compare_stations(control,rows[role,phase])))
    settings = {k:v for k,v in prior[0].items() if k not in ("task_id","cases","velocity_phase","schema")}
    return dict(schema="daedalus.fixture_replication.v1",**settings,task_id=TASK,
                first_station_zero_sha256=ZERO_SHA256,first_station_half_sha256=HALF_SHA256,
                cases=[dict(velocity_phase=phase,**rows[role,phase]) for role,phase in keys],
                within_station_checks=pairs,station_comparisons=comparisons)


if __name__ == "__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
