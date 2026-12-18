"""Compare two row-02 arms at the half-step velocity origin."""
import json

from .embodiment_fixture_tracked_half import frozen, study as replay

CANDIDATE_SHA = "0cd279f7f492bdae95e54e55b52fc4ae26cffbc8fc2fad1e0d65475e485030e8"


def interaction(candidate, baseline):
    if (candidate["role"], baseline["role"]) != ("candidate", "baseline") or any(
            candidate[k] != baseline[k] for k in ("task_sha256", "velocity_phase", "physical_payload_kg")):
        raise ValueError("Expected paired half-step arms")
    return {k: value - baseline["replacement_minus_blend"][k]
            for k, value in candidate["replacement_minus_blend"].items()}


def study():
    candidate = frozen("embodiment-fixture-tracked-half-v1.json", CANDIDATE_SHA)
    baseline = replay(("panel_rows-02", "baseline", .5))
    return dict(schema="daedalus.fixture_tracked_baseline.v1", split="development", baseline=baseline,
                candidate_archive_sha256=CANDIDATE_SHA, candidate_replacement_minus_blend=candidate["replacement_minus_blend"],
                candidate_minus_baseline_update_effect=interaction(candidate, baseline),
                scope="Matched row-02 half-step simulated update policies on each arm's own estimates. "
                      "Structural peaks represent sampled equivalent-static responses.")


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, sort_keys=True, allow_nan=False))
