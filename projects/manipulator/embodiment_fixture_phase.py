"""Paired half-step estimator phase replay on the first development panel row."""
from concurrent.futures import ProcessPoolExecutor
import hashlib
import json

from .embodiment_fixture_replay import ROOT, TASK, case

ZERO_SHA256 = "8a4db46375aa1a520096ab47588cf7d263543ff8408f9af7896aa2aae2f22852"
TRANSFER = ("transfer_samples","transfer_position_rms_m","transfer_orientation_rms_rad","at_2s")


def source():
    raw = (ROOT/"embodiment-fixture-replay-v1.json").read_bytes()
    if hashlib.sha256(raw).hexdigest() != ZERO_SHA256:
        raise ValueError("Frozen zero-phase archive digest mismatch")
    return json.loads(raw)


def match(control, shifted):
    identity = ("role","task_sha256","design_sha256")
    if any(control[k] != shifted[k] for k in identity):
        raise ValueError("Expected the same panel task and arm")
    h = control["fit"].get("raw_history_sha256")
    if not h or shifted["fit"].get("raw_history_sha256") != h:
        raise ValueError("Pre-estimation observation and actuation histories differ or are unavailable")
    if any(control[k] != shifted[k] for k in TRANSFER):
        raise ValueError("Transfer scores differ before the phase intervention")
    return dict(**shifted,estimator_window_history_matches=True,transfer_scores_match=True,
                zero_phase=dict(fitted_mass_kg=control["fit"]["mass_kg"],passed_sampled_task=control["passed_sampled_task"],
                                criterion=control["criterion"],at_4s=control["at_4s"]))


def study():
    baseline = source()
    if baseline["task_id"] != TASK or baseline["split"] != "development" or baseline["velocity_phase"] != 0.:
        raise ValueError("Expected the frozen first-row zero-phase development trial")
    with ProcessPoolExecutor(max_workers=2) as pool:
        shifted = list(pool.map(case, (r["role"] for r in baseline["cases"]), (.5,.5)))
    rows = [match(c,s) for c,s in zip(baseline["cases"],shifted,strict=True)]
    settings = {k:v for k,v in baseline.items() if k not in ("schema","cases","velocity_phase")}
    return dict(schema="daedalus.fixture_phase.v1",**settings,velocity_phase=.5,zero_phase_sha256=ZERO_SHA256,
                history_scope="49 delayed state/torque records used for 48 completed estimator intervals.",
                cases=rows)


if __name__ == "__main__":
    print(json.dumps(study(),sort_keys=True,indent=2,allow_nan=False))
