"""Isolate the hold-onset update on one development arm at a fixed encoder phase."""
import hashlib
import json

from .embodiment_fixture_hold_refit import INTERVALS, estimate_delayed, hold_fit
from .embodiment_fixture_refit_blend import SECOND_SHA
from .embodiment_fixture_selection_audit import MATRIX_SHA
from .embodiment_fixture_slope_tracking import case
from .embodiment_fixture_tracked_load import CELL, capture, frozen
from .embodiment_fixture_tracked_pair import CANDIDATE_SHA, summarize

PAIR_SHA = "513c9e5e7e06b531ef56aee1286825fa0d1598fc14d6512a02909543fa5f3075"


def full_replacement(cell, *, plant_sample):
    if cell != CELL:
        raise ValueError("Expected row-02 zero-phase candidate")
    task, role, _ = cell
    return case("task_jacobian", role=role, task_id=task, include_hold=True,
                early_fit=(INTERVALS, estimate_delayed), hold_fit=hold_fit, plant_sample=plant_sample)


def verify_transfer(before, after):
    def digest(rows):
        encoded = json.dumps(rows, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
        return hashlib.sha256(encoded).hexdigest()
    if any(len(rows) != 768 for rows in (before, after)):
        raise ValueError("Expected complete transfer and hold")
    value = digest(before[:384])
    if digest(after[:384]) != value:
        raise ValueError("Pre-update plant trace differs")
    if any(before[384][k] != after[384][k] for k in ("tick", "q_rad", "velocity_rad_s", "time_s")):
        raise ValueError("Hold-entry state differs")
    return value


def study():
    task, role, phase = CELL
    prior = frozen("embodiment-fixture-tracked-load-v1.json", CANDIDATE_SHA)
    pair = frozen("embodiment-fixture-tracked-pair-v1.json", PAIR_SHA)
    replacements = frozen("embodiment-fixture-refit-matrix-v1.json", SECOND_SHA)
    blends = frozen("embodiment-fixture-blend-matrix-v1.json", MATRIX_SHA)
    controls = {c["role"]: c["refit"] for c in replacements["cases"] if c["velocity_phase"] == phase}
    blend, = (c["blended"] for c in blends["cases"]
              if (c["task_id"], c["role"], c["velocity_phase"]) == CELL)
    control = controls[role]
    current = capture(CELL, "late_only", SECOND_SHA, control, full_replacement)
    transfer_sha = verify_transfer(prior["states"], current["states"])
    def describe(run, rigid, last):
        if run["design_sha256"] != rigid["design_sha256"] or rigid["task_sha256"] != current["task_sha256"]:
            raise ValueError("Structural and rigid identities differ")
        return dict(design_sha256=run["design_sha256"], protocol=run["protocol"],
                    trace_sha256=run["trace_sha256"], peak_hold=run["peak_by_period"]["hold"],
                    last_structural_sample=last, rigid_at_4s=rigid["at_4s"], dwell=rigid["criterion"],
                    hold_controller_mass_kg=rigid["hold_fit"]["mass_kg"])
    summaries = dict(candidate_replacement=describe(summarize(current), control, current["states"][-1]),
                     candidate_blend=describe(pair["candidate"], blend, prior["states"][-1]),
                     baseline_replacement=describe(pair["baseline"], controls["baseline"], None))
    target = summaries["candidate_replacement"]
    deltas = {}
    for name in ("candidate_blend", "baseline_replacement"):
        other = summaries[name]
        deltas[name] = dict(peak_hold={metric: p["value"] - other["peak_hold"][metric]["value"]
                                       for metric, p in target["peak_hold"].items()},
                            rigid_at_4s={k: target["rigid_at_4s"][k] - other["rigid_at_4s"][k]
                                         for k in ("position_norm_m", "angle_rad", "speed_m_s")})
    return dict(schema="daedalus.fixture_tracked_update.v1", task_id=task, split="development", velocity_phase=phase,
                physical_payload_kg=current["physical_payload_kg"], task_sha256=current["task_sha256"],
                refs=dict(candidate_trace=CANDIDATE_SHA, tracked_pair=PAIR_SHA, refits=SECOND_SHA, blends=MATRIX_SHA),
                candidate_transfer_trace_sha256=transfer_sha, hold_entry_q_and_velocity_exact=True,
                replacement_rigid_replay_exact=True, cases=summaries, replacement_minus=deltas,
                max_elbow_projection_residual_nm=current["max_elbow_projection_residual_nm"],
                scope=current["scope"]+" Last structural sample is at 767/192 s. The compact baseline archive "
                      "has no final structural sample. All three have a rigid endpoint at 4 s. The same-arm "
                      "contrast changes the hold update only. The cross-arm comparison uses each arm's own estimates.")


if __name__ == "__main__":
    print(json.dumps(study(), indent=2, sort_keys=True, allow_nan=False))
