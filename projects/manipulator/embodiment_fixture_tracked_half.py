"""Paired row-02 candidate response at the half-step velocity encoder origin."""
from concurrent.futures import ProcessPoolExecutor
from functools import partial
import json

from .embodiment_fixture_hold_refit import INTERVALS, hold_fit
from .embodiment_fixture_live_phase import fit_shifted
from .embodiment_fixture_refit_blend import SECOND_SHA, development_trial
from .embodiment_fixture_selection_audit import MATRIX_SHA
from .embodiment_fixture_slope_tracking import case
from .embodiment_fixture_tracked_load import capture, frozen
from .embodiment_fixture_tracked_pair import summarize
from .embodiment_fixture_tracked_update import verify_transfer
from .embodiment_fixture_update_interactions import FACTORIAL_SHA

CELL = ("panel_rows-02", "candidate", .5)


def full_replacement(cell, *, plant_sample):
    if cell not in (CELL, ("panel_rows-02", "baseline", .5)):
        raise ValueError("Expected a half-step row-02 arm")
    task, role, phase = cell
    return case("task_jacobian", role=role, task_id=task, include_hold=True, early_fit=(INTERVALS, fit_shifted),
                hold_fit=partial(hold_fit, velocity_phase=phase), plant_sample=plant_sample)


def compare(blend, replacement, cell=CELL):
    if any((r["task_id"], r["role"], r["velocity_phase"]) != cell for r in (blend, replacement)):
        raise ValueError("Unexpected comparison cell")
    if (blend["protocol"], replacement["protocol"]) != ("blended", "late_only") or any(
            blend[k] != replacement[k] for k in ("design_sha256", "task_sha256", "physical_payload_kg")):
        raise ValueError("Expected matched physics and ordered update protocols")
    return verify_transfer(blend["states"], replacement["states"])


def study(cell=CELL):
    task, role, phase = cell
    blends = frozen("embodiment-fixture-blend-matrix-v1.json", MATRIX_SHA)
    late = frozen("embodiment-fixture-refit-matrix-v1.json", SECOND_SHA)
    zero = frozen("embodiment-fixture-tracked-factorial-v1.json", FACTORIAL_SHA)
    blend, = (r["blended"] for r in blends["cases"] if (r["task_id"], r["role"], r["velocity_phase"]) == cell)
    replacement, = (r["refit"] for r in late["cases"] if (late["task_id"], r["role"], r["velocity_phase"]) == cell)
    if blend["fit"] != replacement["fit"] or blend["hold_fit"]["late_fit"] != replacement["hold_fit"]:
        raise ValueError("Underlying mass fits differ")
    with ProcessPoolExecutor(max_workers=2) as pool:
        b = pool.submit(capture, cell, "blended", MATRIX_SHA, blend, development_trial)
        r = pool.submit(capture, cell, "late_only", SECOND_SHA, replacement, full_replacement)
        before, after = b.result(), r.result()
    transfer_sha = compare(before, after, cell)
    cases = {}
    for name, run, rigid in (("blend", before, blend), ("replacement", after, replacement)):
        summary = summarize(run)
        cases[name] = dict(**summary, last_structural_sample=run["states"][-1], rigid_at_4s=rigid["at_4s"],
                           dwell=rigid["criterion"], hold_controller_mass_kg=rigid["hold_fit"]["mass_kg"])
    delta = {metric: v["value"] - before["peak_by_period"]["hold"][metric]["value"]
             for metric, v in after["peak_by_period"]["hold"].items()}
    delta.update({k: replacement["at_4s"][k] - blend["at_4s"][k] for k in ("position_norm_m", "angle_rad", "speed_m_s")})
    reference = zero["replacement_minus_blend_by_arm"][role]
    return dict(schema="daedalus.fixture_tracked_half.v1", split="development", task_id=task, velocity_phase=phase,
                role=role, task_sha256=after["task_sha256"], design_sha256=after["design_sha256"],
                physical_payload_kg=after["physical_payload_kg"], cases=cases, exact_prehold_samples=384,
                prehold_sha256=transfer_sha, hold_entry_q_velocity_exact=True, shared_mass_fit_evidence_exact=True,
                replacement_minus_blend=delta, zero_origin_effect=reference, zero_origin_archive_sha256=FACTORIAL_SHA,
                opposite_effect_sign={k:(v > 0 and reference[k] < 0) or (v < 0 and reference[k] > 0) for k,v in delta.items()},
                scope=after["scope"]+f" One {role} and development station. Both archives reproduce the frozen "
                      "rigid results. An effect compares full replacement to a 50:50 blend of the same estimates.")


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, sort_keys=True, allow_nan=False))
