"""Two frozen arms by two causal hold updates at one development station and phase."""
import json

from .embodiment_fixture_phase_hold import verify_transfer
from .embodiment_fixture_refit_blend import development_trial
from .embodiment_fixture_tracked_load import MATRIX_SHA, capture, frozen
from .embodiment_fixture_tracked_pair import BASELINE, REFIT_SHA, summarize
from .embodiment_fixture_tracked_update import PAIR_SHA

UPDATE_SHA = "274a321df3d49fd63d3d697bb0bb8b43d18592aa4164209ee7b010af1cc2b06a"


def measurements(cell):
    return {**{key: record["value"] for key, record in cell["peak_hold"].items()},
            **{key: cell["rigid_at_4s"][key] for key in ("position_norm_m", "angle_rad", "speed_m_s")}}


def contrasts(cases):
    effects = {}
    for arm in ("candidate", "baseline"):
        blend, late = (cases[f"{arm}_{name}"] for name in ("blend", "replacement"))
        if blend["design_sha256"] != late["design_sha256"] or (blend["protocol"], late["protocol"]) != ("blended", "late_only"):
            raise ValueError("Expected matched arm and distinct ordered hold protocols")
        reference = measurements(blend)
        effects[arm] = {metric: value - reference[metric] for metric, value in measurements(late).items()}
    interaction = {k: value - effects["baseline"][k] for k, value in effects["candidate"].items()}
    return effects, interaction


def study():
    prior = frozen("embodiment-fixture-tracked-update-v1.json", UPDATE_SHA)
    pair = frozen("embodiment-fixture-tracked-pair-v1.json", PAIR_SHA)
    blends = frozen("embodiment-fixture-blend-matrix-v1.json", MATRIX_SHA)
    replacement = frozen("embodiment-fixture-hold-refit-v1.json", REFIT_SHA)["refit"]
    blend, = (c["blended"] for c in blends["cases"] if (c["task_id"], c["role"], c["velocity_phase"]) == BASELINE)
    verify_transfer(replacement, blend)
    if blend["hold_samples"][0] != replacement["hold_samples"][0] or blend["hold_fit"]["late_fit"] != replacement["hold_fit"]:
        raise ValueError("Baseline hold entry or late estimator evidence differs")
    tracked = capture(BASELINE, "blended", MATRIX_SHA, blend, development_trial)
    summary = summarize(tracked)
    peaks = summary["peak_by_period"]
    # Canonicalize tuple-valued corner signs to their archived JSON array representation.
    if json.loads(json.dumps(peaks["transfer"])) != pair["baseline"]["peak_by_period"]["transfer"]:
        raise ValueError("Baseline transfer peak witnesses differ")
    cases = dict(prior["cases"], baseline_blend=dict(
        design_sha256=summary["design_sha256"], protocol="blended", trace_sha256=summary["trace_sha256"],
        peak_hold=peaks["hold"], last_structural_sample=tracked["states"][-1], rigid_at_4s=blend["at_4s"],
        dwell=blend["criterion"], hold_controller_mass_kg=blend["hold_fit"]["mass_kg"]))
    effects, interaction = contrasts(cases)
    return dict(schema="daedalus.fixture_tracked_factorial.v1", split="development", task_id=BASELINE[0],
                velocity_phase=BASELINE[2], task_sha256=tracked["task_sha256"], physical_payload_kg=tracked["physical_payload_kg"],
                refs=dict(three_cases=UPDATE_SHA, baseline_transfer_peak=PAIR_SHA, blends=MATRIX_SHA, replacement=REFIT_SHA),
                baseline_rigid_replay_exact=True, baseline_transfer_peak_witnesses_exact=True,
                baseline_transfer_scores_and_fits_exact=True, cases=cases, replacement_minus_blend_by_arm=effects,
                candidate_minus_baseline_update_effect=interaction, max_baseline_blend_elbow_residual_nm=summary["max_elbow_projection_residual_nm"],
                scope=tracked["scope"]+" One deterministic paired contrast at one station and encoder origin. "
                      "The arms have separate fitted masses. The prior baseline replacement retains peak "
                      "witnesses and rigid endpoint but lacks a final structural sample and per-tick transfer trace.")


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, sort_keys=True, allow_nan=False))
