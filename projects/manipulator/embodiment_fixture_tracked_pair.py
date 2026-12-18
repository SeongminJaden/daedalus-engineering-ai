"""Compare two frozen row-02 development assignments at the zero velocity origin."""
import hashlib
import json

from .embodiment_fixture_hold_refit import INTERVALS, estimate_delayed, hold_fit, threshold_history
from .embodiment_fixture_refit_matrix import REFIT_SHA
from .embodiment_fixture_slope_tracking import case
from .embodiment_fixture_tracked_load import capture, frozen

CANDIDATE_SHA = "e576d8f4093aa2a660b1225b07428b0ef20e62d19d1845fd6b4d212cbc6fb164"
BASELINE = ("panel_rows-02", "baseline", 0.)


def baseline(cell, *, plant_sample):
    if cell != BASELINE:
        raise ValueError("Expected the frozen baseline assignment")
    task, role, _ = cell
    result = case("task_jacobian", role=role, task_id=task, include_hold=True,
                  early_fit=(INTERVALS, estimate_delayed), hold_fit=hold_fit, plant_sample=plant_sample)
    return dict(**result, **threshold_history(result["hold_samples"]))


def summarize(run):
    states = run["states"]
    if not run["archive_replay_exact"] or [row["tick"] for row in states] != list(range(768)):
        raise ValueError("Expected a verified 768-sample replay")
    periods = {}
    for name, start in (("transfer", 0), ("hold", 384)):
        witnesses = {}
        for metric, field in (("absolute_root_normal_pa", "signed_root_normal_pa"), ("tool_bend_m", "tool_bend_m")):
            witness = max(states[start:start+384], key=lambda row: abs(row[field]))
            peak = run["peak_by_period"][name][metric]
            if peak != dict(value=abs(witness[field]), tick=witness["tick"], time_s=witness["time_s"]):
                raise ValueError("Peak witness differs from plant trace")
            witnesses[metric] = dict(value=peak["value"], witness=witness)
        periods[name] = witnesses
    encoded = json.dumps(states, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    return dict(role=run["role"], protocol=run["protocol"], design_sha256=run["design_sha256"],
                trace_sha256=hashlib.sha256(encoded).hexdigest(), source_sha256=run["matrix_sha256"],
                archive_replay_exact=True, sample_count=len(states), peak_by_period=periods,
                max_elbow_projection_residual_nm=run["max_elbow_projection_residual_nm"])


def study():
    candidate = frozen("embodiment-fixture-tracked-load-v1.json", CANDIDATE_SHA)
    archive = frozen("embodiment-fixture-hold-refit-v1.json", REFIT_SHA)
    control = archive["refit"]
    if (candidate["task_id"], candidate["velocity_phase"], candidate["split"], candidate["role"],
        candidate["protocol"], candidate["task_sha256"]) != (
            BASELINE[0], 0., "development", "candidate", "blended", control["task_sha256"]):
        raise ValueError("Candidate and baseline must share the development task and origin")
    b = summarize(capture(BASELINE, "late_only", REFIT_SHA, control, baseline))
    c = summarize(candidate)
    delta = {period: {metric: peak["value"] - c["peak_by_period"][period][metric]["value"]
                      for metric, peak in peaks.items()} for period, peaks in b["peak_by_period"].items()}
    return dict(schema="daedalus.fixture_tracked_pair.v1", split="development", task_id=BASELINE[0],
                velocity_phase=0., task_sha256=candidate["task_sha256"], physical_payload_kg=candidate["physical_payload_kg"],
                candidate_archive_sha256=CANDIDATE_SHA, baseline=b, candidate=c,
                baseline_minus_candidate_peak=delta, scope=candidate["scope"] +
                " Both arm geometry and hold update protocol differ. Peak differences describe this assigned pair.")


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, sort_keys=True, allow_nan=False))
